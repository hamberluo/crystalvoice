// Headless GBC runner on libretro-mgba, the core GoGBA ships. Driven by gbrun.py.
// usage: gbrun rom [sav]; one command a line on stdin, tab-separated; one hex reply line each ("-" when empty).
// libretro.c is included for its static `core`.
#include "libretro.c"

#include <mgba/internal/gb/gb.h>
#include <mgba/internal/gba/gxa.h>
#include <mgba/internal/sm83/sm83.h>
#include <stdio.h>
#include <unistd.h>

static uint16_t keys;
static uint16_t screen[160 * 144];
static FILE *out;

static bool on_env(unsigned cmd, void *data) { (void)cmd; (void)data; return false; }
static void on_video(const void *data, unsigned w, unsigned h, size_t pitch) {
	if (data && w == 160 && h == 144)
		for (unsigned y = 0; y < h; y++) memcpy(screen + y * w, (const uint8_t *)data + y * pitch, w * 2);
}
static FILE *heard;   // $GBRUN_PCM: what is heard, 16-bit stereo at the core's rate
static size_t on_audio(const int16_t *data, size_t frames) {
	if (heard) fwrite(data, 4, frames, heard);
	return frames;
}
static void on_sample(int16_t l, int16_t r) { (void)l; (void)r; }
static void on_poll(void) {}
static int16_t on_input(unsigned port, unsigned dev, unsigned idx, unsigned id) {
	(void)idx;
	return port == 0 && dev == RETRO_DEVICE_JOYPAD && id < 16 ? keys >> id & 1 : 0;
}

// A Game Boy Printer: answers every packet, and keeps the tiles it is sent.
static struct GBSIODriver printer;
static uint8_t printed[0x4000], packet[0x290];
static size_t printed_size, packet_size;
static uint8_t printer_out, printer_in;

static void printer_write_sb(struct GBSIODriver *d, uint8_t v) { (void)d; printer_in = v; }
static uint8_t printer_write_sc(struct GBSIODriver *d, uint8_t v) {
	if ((v & 0x81) != 0x81) return v;
	d->p->pendingSB = printer_out;
	printer_out = 0;
	if (packet_size < sizeof packet) packet[packet_size++] = printer_in;
	if (packet[0] != 0x88 || (packet_size > 1 && packet[1] != 0x33)) packet_size = 0;
	if (packet_size < 6) return v;
	size_t n = packet[4] | packet[5] << 8;   // 88 33 command compression size(2) data checksum(2), then two bytes for the answer
	if (packet_size == n + 8) printer_out = 0x81;
	if (packet_size == n + 10) {
		if (packet[2] == 4 && printed_size + n <= sizeof printed) {
			memcpy(printed + printed_size, packet + 6, n);
			printed_size += n;
		}
		packet_size = 0;
	}
	return v;
}

// Fast-forward as GoGBA does it: the game's music keeps 1x in a lane of its own, apart from the pack's.
static int speed = 1;
static int lane_frames, lane_loud;
static FILE *film;   // every frame, as in screen

static void run(int frames) {
	static int due;
	while (frames-- > 0) {
		retro_run();
		if (film) fwrite(screen, sizeof screen, 1, film);
		if (speed == 1 || ++due < speed) continue;
		due = 0;
		retro_bgm_run(1);
		int16_t lane[2048 * 2];
		size_t n = RealtimeBgmRead(realtimeBgm, lane, 2048);
		int low = INT16_MAX, high = INT16_MIN;
		for (size_t i = 0; i < n; i++) {
			if (lane[i * 2] < low) low = lane[i * 2];
			if (lane[i * 2] > high) high = lane[i * 2];
		}
		lane_frames++;
		lane_loud += high - low > 500;
	}
}

// $GBRUN_READ: a folder for the map of the ROM's bytes that the game read as data, a bit each. See tools/zh/unseen.py.
static uint8_t rom_read[0x800000 / 8];
static uint8_t (*load8)(struct SM83Core *, uint16_t);
static uint8_t noting_load8(struct SM83Core *cpu, uint16_t address) {
	if (address < 0x8000) {
		const struct GBMemory *m = &((struct GB *)cpu->master)->memory;
		uint32_t at = address < 0x4000 ? address : m->currentBank * 0x4000 + (address & 0x3fff);
		if (at < sizeof rom_read * 8) rom_read[at >> 3] |= 1 << (at & 7);
	}
	return load8(cpu, address);
}
static void keep_read(void) {
	char path[1024];
	snprintf(path, sizeof path, "%s/%d", getenv("GBRUN_READ"), getpid());
	FILE *f = fopen(path, "wb");
	if (f) { fwrite(rom_read, sizeof rom_read, 1, f); fclose(f); }
}

static void reply(const void *data, size_t n) {
	const uint8_t *p = data;
	if (!n) fputc('-', out);
	while (n--) fprintf(out, "%02x", *p++);
	fputc('\n', out);
	fflush(out);
}

static int button(const char *name) {
	static const struct { const char *name; int id; } ids[] = {
		{"a", RETRO_DEVICE_ID_JOYPAD_A}, {"b", RETRO_DEVICE_ID_JOYPAD_B},
		{"start", RETRO_DEVICE_ID_JOYPAD_START}, {"select", RETRO_DEVICE_ID_JOYPAD_SELECT},
		{"up", RETRO_DEVICE_ID_JOYPAD_UP}, {"down", RETRO_DEVICE_ID_JOYPAD_DOWN},
		{"left", RETRO_DEVICE_ID_JOYPAD_LEFT}, {"right", RETRO_DEVICE_ID_JOYPAD_RIGHT}};
	for (size_t i = 0; i < sizeof ids / sizeof *ids; i++)
		if (!strcmp(ids[i].name, name)) return ids[i].id;
	return -1;
}

static int load_save(const char *path) {
	size_t n = retro_get_memory_size(RETRO_MEMORY_SAVE_RAM);
	FILE *f = fopen(path, "rb");
	if (!f || !n) return 0;
	size_t got = fread(retro_get_memory_data(RETRO_MEMORY_SAVE_RAM), 1, n, f);
	fclose(f);
	retro_reset();
	return got > 0;
}

int main(int argc, char **argv) {
	out = fdopen(dup(1), "w");
	dup2(2, 1);   // the core's own prints must not mix with replies
	if (argc < 2) { fprintf(stderr, "usage: gbrun rom [sav]\n"); return 2; }
	retro_set_environment(on_env);
	retro_set_video_refresh(on_video);
	retro_set_audio_sample_batch(on_audio);
	retro_set_audio_sample(on_sample);
	retro_set_input_poll(on_poll);
	retro_set_input_state(on_input);
	if (getenv("GBRUN_PCM")) heard = fopen(getenv("GBRUN_PCM"), "wb");
	retro_init();
	struct retro_game_info game = { .path = argv[1] };
	if (!retro_load_game(&game)) { fprintf(stderr, "cannot load %s\n", argv[1]); return 1; }
	if (argc > 2 && !load_save(argv[2])) { fprintf(stderr, "cannot load save %s\n", argv[2]); return 1; }
	struct GB *gb = core->board;
	if (getenv("GBRUN_READ")) {
		load8 = gb->cpu->memory.load8;
		gb->cpu->memory.load8 = noting_load8;
		atexit(keep_read);
	}
	reply(NULL, 0);

	char line[16384];
	while (fgets(line, sizeof line, stdin)) {
		line[strcspn(line, "\n")] = 0;
		char *arg[4] = { line, "", "", "" };
		for (int i = 1; i < 4; i++) {
			char *tab = strchr(arg[i - 1], '\t');
			if (!tab) break;
			*tab = 0;
			arg[i] = tab + 1;
		}
		const char *cmd = arg[0];
		if (!strcmp(cmd, "wait")) {
			run(atoi(arg[1]));
			reply(NULL, 0);
		} else if (!strcmp(cmd, "press")) {
			int id = button(arg[1]);
			if (id < 0) { fprintf(stderr, "unknown button %s\n", arg[1]); return 1; }
			for (int n = atoi(arg[2]); n > 0; n--) {
				keys = 1 << id;
				run(4);
				keys = 0;
				run(20);
			}
			reply(NULL, 0);
		} else if (!strcmp(cmd, "hold")) {   // until the next press or hold
			keys = 0;
			for (char *b = strtok(arg[1], "+"); b; b = strtok(NULL, "+"))
				if (button(b) >= 0) keys |= 1 << button(b);
			reply(NULL, 0);
		} else if (!strcmp(cmd, "shot")) {
			reply(screen, sizeof screen);
		} else if (!strcmp(cmd, "vram")) {
			reply(gb->video.vram, 0x4000);
		} else if (!strcmp(cmd, "oam")) {
			reply(gb->video.oam.raw, 160);
		} else if (!strcmp(cmd, "read")) {
			int bank = atoi(arg[1]), addr = atoi(arg[2]), n = atoi(arg[3]);
			uint8_t buf[0x4000];
			if (n < 1 || n > (int)sizeof buf) { fprintf(stderr, "bad length %d\n", n); return 1; }
			for (int i = 0; i < n; i++) buf[i] = core->rawRead8(core, addr + i, bank);
			reply(buf, n);
		} else if (!strcmp(cmd, "write")) {   // ROM too
			int bank = atoi(arg[1]), addr = atoi(arg[2]);
			for (const char *p = arg[3]; p[0] && p[1]; p += 2) {
				unsigned v;
				sscanf(p, "%2x", &v);
				if (addr >> 13 == 5) gb->memory.sram[bank * 0x2000 + addr++ % 0x2000] = v;   // even while it is switched off
			else core->rawWrite8(core, addr++, bank, v);
			}
			reply(NULL, 0);
		} else if (!strcmp(cmd, "rombyte")) {   // through the cartridge's bank register, as the game does it
			int old = gb->memory.currentBank;
			core->busWrite8(core, 0x2000, atoi(arg[1]));
			uint8_t v = core->busRead8(core, atoi(arg[2]));
			core->busWrite8(core, 0x2000, old);
			reply(&v, 1);
		} else if (!strcmp(cmd, "gxa")) {   // a register of the external audio
			uint16_t v = GXARead16(gb->gxa, atoi(arg[1]));
			reply(&v, 2);
		} else if (!strcmp(cmd, "film")) {   // into path.video and path.pcm, until the next one; no path: stops
			if (film) fclose(film);
			if (heard) fclose(heard);
			film = heard = NULL;
			if (*arg[1]) {
				char path[1024];
				snprintf(path, sizeof path, "%s.video", arg[1]);
				film = fopen(path, "wb");
				snprintf(path, sizeof path, "%s.pcm", arg[1]);
				heard = fopen(path, "wb");
				if (!film || !heard) { fprintf(stderr, "cannot film to %s\n", arg[1]); return 1; }
			}
			reply(NULL, 0);
		} else if (!strcmp(cmd, "speed")) {
			speed = atoi(arg[1]);
			if (speed < 1 || !realtimeBgm) { fprintf(stderr, "no speed %d\n", speed); return 1; }
			retro_bgm_set_speed(speed, true);
			reply(NULL, 0);
		} else if (!strcmp(cmd, "lane")) {   // in how many percent of its frames the game's own music sounded since the last time
			uint16_t v = lane_frames ? 100 * lane_loud / lane_frames : 0;
			lane_frames = lane_loud = 0;
			reply(&v, 2);
		} else if (!strcmp(cmd, "save")) {
			reply(retro_get_memory_data(RETRO_MEMORY_SAVE_RAM), retro_get_memory_size(RETRO_MEMORY_SAVE_RAM));
		} else if (!strcmp(cmd, "printer")) {   // connects one, and replies with what it has printed
			printer.writeSB = printer_write_sb;
			printer.writeSC = printer_write_sc;
			if (gb->sio.driver != &printer) GBSIOSetDriver(&gb->sio, &printer);
			reply(printed, printed_size);
		} else if (!strcmp(cmd, "info")) {
			uint32_t v[2] = { gb->memory.romSize, gb->memory.mbcType };
			reply(v, sizeof v);
		} else {
			fprintf(stderr, "unknown command %s\n", cmd);
			return 1;
		}
	}
	return 0;
}
