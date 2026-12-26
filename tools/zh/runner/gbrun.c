// Headless GBC runner on libretro-mgba, the core GoGBA ships. Driven by gbrun.py.
// usage: gbrun rom [sav]; one command a line on stdin, tab-separated; one hex reply line each ("-" when empty).
// libretro.c is included for its static `core`.
#include "libretro.c"

#include <mgba/internal/gb/gb.h>
#include <mgba/internal/gba/gxa.h>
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

static void run(int frames) { while (frames-- > 0) retro_run(); }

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
				core->rawWrite8(core, addr++, bank, v);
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
		} else if (!strcmp(cmd, "save")) {
			reply(retro_get_memory_data(RETRO_MEMORY_SAVE_RAM), retro_get_memory_size(RETRO_MEMORY_SAVE_RAM));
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
