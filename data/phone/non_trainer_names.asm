NonTrainerCallerNames:
; entries correspond to PHONECONTACT_* constants (see constants/trainer_constants.asm)
	table_width 2
	dw EmptyString
	dw .mom
	dw .bikeshop
	dw .bill
	dw .elm
	dw .lyra
	dw .buena
	assert_table_length NUM_NONTRAINER_PHONECONTACTS + 1

if DEF(ZH)
; the class starts seven columns from the name
.mom:      db "Mom:@"
.bill:     db "Bill: #maniac@"
.elm:      db "Prof.Elm: #mon Prof.@"
.bikeshop: db "Miracle Cycle:@"
.lyra:     db "Lyra: <PK><MN> Trainer@"
.buena:    db "Buena: Disc Jockey@"
else
.mom:
	text  "Mom:"
	done
.bill:
	text  "Bill:"
	next1 "   #maniac"
	done
.elm:
	text  "Prof.Elm:"
	next1 "   #mon Prof."
	done
.bikeshop:
	text  "Miracle Cycle:"
	done
.lyra:
	text  "Lyra:"
	next1 "   <PK><MN> Trainer"
	done
.buena:
	text  "Buena:"
	next1 "   Disc Jockey"
	done
endc
