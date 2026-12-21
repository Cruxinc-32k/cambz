/*
**	File:	machine.h
**
**	(C)opyright 1987-1992 InfoTaskforce.
*/

/*
**	Compiler Customisation Variables:
**
**		INTERPRETER		: Interpreter Number - indicates the type of the
**						  target machine.
**		MODE_BITS		: The bits to set in the "mode_bits" byte of the
**						  game file header to indicate target system
**						  capabilities.
**		SCREEN_WIDTH	: Number of Characters per Screen Line.
**		SCREEN_HEIGHT	: Number of Screen Lines.
**		READ_STRING		: String used by fopen to open a file in read mode.
**		WRITE_STRING	: String used by fopen to open a file in write mode.
**		APPEND_STRING	: String used by fopen to open a file in append mode.
**		Void			: Defines the "void" type.
**		HUGE			: Used in the type definition of pointers.
**						  This is included for MSDOS and other Intel 80x86
**						  C Compilers with segment based memory models.
**		MALLOC			: Name of the memory allocation routine.
**		FREE			: Name of the memory deallocation routine.
**		main			: Name of the initial C procedure ( LSC Only ).
**		TIME_FUNCTION	: Time function ( returning a long ) used to seed
**						  the random number generator.
**		ONE_SECOND		: The value used by "TIME_FUNCTION" to indicate the
**						  passing of a tenth of a second of real time,
**						  the unit of a timed read (CambZ: it was one
**						  second, and the time divided by 10).
**		INIT_SIGNAL		: Routine to perform any special initialisation for
**						  signal trapping routines.
**		SIGNAL_QUIT		: Routine to perform any signal cleanup and/or handling.
**						  An integer is passed to this routine to specify
**						  the action required.
**		RCFILE			: String containing name of initialization file.
**
**		INIT_IO			: Routine to perform any special initialisation for
**						  the I/O routines.
**		EXIT_IO			: Routine to restore any I/O modes when the
**						  program exits.
**		FLUSH_IO		: Routine to send any output held back, before input
**						  (CambZ).
**		PUT_CHAR		: Routine to send a character to "stdout".
**		GOTO_XY			: Routine to move the cursor to a given screen position.
**		GET_X			: Routine to get the cursor's x-coordinate.
**		GET_Y			: Routine to get the cursor's y-coordinate.
**		USE_WINDOW		: Routine used to set a screen window's scroll region.
**		GET_CH			: Routine to get a character from "stdin" without echo.
**		KBD_HIT			: Routine to detect whether there is a character waiting
**						  to be read from "stdin".
**		ERASE_TO_EOLN	: Routine to Erase the current Screen Line.
**		ERASE_WINDOW	: Routine to Erase several consecutive Screen Lines.
**		SAVE_CURSOR		: Routine to Save the Current Cursor Position.
**		RESTORE_CURSOR	: Routine to Restore the Current Cursor Position.
**		PLAY_SOUND		: Routine to Play the required Sound.
**		SET_FONT		: Routine to Set the Current Font.
*/

#ifndef	__MACHINE__

#define		__MACHINE__

/*
**	If "ANSI_COLOR" is defined, then "ANSI_ESCAPE" and "WANT_COLOR"
**	should also be defined.
*/


/*
**	If "SYS_V" or "BSD" is defined, then "UNIX" should also be defined.
**	If "MSC" or "TURBOC" is defined, then "MSDOS" should also be defined.
*/





/*
**	If CURSES_COLOR is defined, define CURSES, and, if appropriate, 
**	define WANT_COLOR
*/


/*
**	UNIX Constants
*/


/*
**	Lightspeed C Version 2.01 Constants (Macintosh)
*/


/*
**	THINK C Version 4.0 Constants (Macintosh)
*/


/*
**	MS-DOS Constants.
**
**	There are 3 different sets of MS-DOS constants defined here.
**	Those for Microsoft C (#define MSC), those for Borland C/Turbo C
**	(#define TURBOC), and a generic set. If neither MSC nor TURBOC
**	are defined then the generic set of constants will be used.
**
**	No "MALLOC" ( or "FREE" ) functions are defined in the generic
**	version, hence attempting to compile this version will produce
**	errors. The generic version uses ansi video routines which should
**	work with most MS-DOS ANSI.SYS files. If your ANSI.SYS does not support
**	the <ESC>[nJ sequence, then "SIMPLE_ANSI_ESCAPE" should also be defined.
**
**	Windowed scrolling is implemented using the INT 10h interrupt
**	function in "msdos_putchar()". This is done using the "int86 ()"
**	function defined in <dos.h>:
**
**		int
**		int86 ( intno,inregs,outregs )
**		int			intno ;
**		union REGS	*inregs ;
**		union REGS	*outregs ;
**
**	If your compiler does not support these features, please add an
**	extra definition rather than modifying the generic definition.
*/


/*
**	Amiga Constants.
*/


/*
**	CambZ: Acorn Panos, on a BBC Micro with a 32016 Second Processor.
**	Everything but the host build ("-DHOST") is for Panos. The routines
**	are at the end of "czio.c".
**
**	The screen is 80 columns by 25 lines (MODE 3), but the interpreter
**	uses 79: a character in the last column of a text window's last line
**	makes the VDU drivers scroll the window at once. "INIT_IO" sets that
**	size, except in batch mode, which keeps the host's 80 by 24 so that
**	the transcripts are the same. The time is in
**	centiseconds, and "ONE_SECOND" is a tenth of a second, the unit of
**	a timed read.
**
**	Panos's own procedures are declared "asm". "PANOS_CHECK" leaves that
**	out, so that clang can read the Panos code (tools/fix-acorn-c.py
**	--panos).
*/

#ifndef	HOST

#ifdef	PANOS_CHECK
#define		PANOS_ASM
#else	/* PANOS_CHECK */
#define		PANOS_ASM		asm
#endif	/* PANOS_CHECK */

extern long	panos_time () ;
extern int	panos_get_x () ;
extern int	panos_get_y () ;
extern int	panos_get_ch () ;
extern int	panos_kbd_hit () ;

#define		TIME_FUNCTION	panos_time ()
#define		ONE_SECOND		10L
#define		INIT_IO			panos_init_io
#define		EXIT_IO			panos_exit_io
#define		FLUSH_IO		panos_flush
#define		PUT_CHAR		panos_putchar
#define		GOTO_XY			panos_goto_xy
#define		GET_X			panos_get_x
#define		GET_Y			panos_get_y
#define		USE_WINDOW		panos_use_window
#define		GET_CH			panos_get_ch
#define		KBD_HIT			panos_kbd_hit
#define		ERASE_TO_EOLN	panos_erase_to_eoln
#define		ERASE_WINDOW	panos_erase_window

#endif	/* HOST */

/*
**	Default Constant Settings
*/

#ifndef	INTERPRETER
#define		INTERPRETER		APPLE_2E
#endif	/* INTERPRETER */

#ifndef	MODE_BITS
#define		MODE_BITS		0
#endif	/* MODE_BITS */

#ifndef	SCREEN_WIDTH
#define		SCREEN_WIDTH	80
#endif	/* SCREEN_WIDTH */

#ifndef	SCREEN_HEIGHT
#define		SCREEN_HEIGHT	24
#endif	/* SCREEN_HEIGHT */

#ifndef	READ_STRING
#define		READ_STRING		"r"
#endif	/* READ_STRING */

#ifndef	WRITE_STRING
#define		WRITE_STRING	"w"
#endif	/* WRITE_STRING */

#ifndef	APPEND_STRING
#define		APPEND_STRING	"a"
#endif	/* APPEND_STRING */

#ifndef	Void
#define		Void			int
#endif	/* Void */

#ifndef	RCFILE
#define		RCFILE			"infocom.rc"	/* CambZ: the generic build had none */
#endif	/* RCFILE */

#ifndef	HUGE
#define		HUGE
#endif	/* HUGE */

#ifndef	MALLOC
#define		MALLOC(s)		malloc(s)
#endif	/* MALLOC */

#ifndef	FREE
#define		FREE(p)			free((char *)p)
#endif	/* FREE */

#ifndef	TIME_FUNCTION
#define		TIME_FUNCTION	-1L
#endif	/* TIME_FUNCTION */

#ifndef	ONE_SECOND
#define		ONE_SECOND		1
#endif	/* ONE_SECOND */

#ifndef	INIT_SIGNAL
#define		INIT_SIGNAL		default_signal_init
#endif	/* INIT_SIGNAL */

#ifndef	SIGNAL_QUIT
#define		SIGNAL_QUIT		default_signal_quit
#endif	/* SIGNAL_QUIT */

#ifndef	INIT_IO
#define		INIT_IO			null_io
#endif	/* INIT_IO */

#ifndef	EXIT_IO
#define		EXIT_IO			null_io
#endif	/* EXIT_IO */

#ifndef	FLUSH_IO
#define		FLUSH_IO		default_flush	/* CambZ: before input */
#endif	/* FLUSH_IO */

#ifndef	PUT_CHAR
#define		PUT_CHAR		default_putchar
#endif	/* PUT_CHAR */

#ifndef	GOTO_XY
#define		GOTO_XY			default_goto_xy
#endif	/* GOTO_XY */

#ifndef	GET_X
#define		GET_X			default_get_x
#endif	/* GET_X */

#ifndef	GET_Y
#define		GET_Y			default_get_y
#endif	/* GET_Y */

#ifndef	USE_WINDOW
#define		USE_WINDOW		default_use_window
#endif	/* USE_WINDOW */

/*
**	CambZ: a function, not "getchar", which "stdio.h" defines as a macro
**	with arguments: Acorn's preprocessor expands the "#define" below even
**	when "GET_CH" is defined already and it is skipped, and stops at a
**	"getchar" without them.
*/

#ifndef	GET_CH
#define		GET_CH			default_get_ch
#endif	/* GET_CH */

#ifndef	KBD_HIT
#define		KBD_HIT			default_kbd_hit
#endif	/* KBD_HIT */

#ifndef	ERASE_TO_EOLN
#define		ERASE_TO_EOLN	null_io
#endif	/* ERASE_TO_EOLN */

#ifndef	ERASE_WINDOW
#define		ERASE_WINDOW	default_erase_window
#endif	/* ERASE_WINDOW */

#ifndef	SAVE_CURSOR
#define		SAVE_CURSOR		default_save_cursor
#endif	/* SAVE_CURSOR */

#ifndef	RESTORE_CURSOR
#define		RESTORE_CURSOR	default_restore_cursor
#endif	/* RESTORE_CURSOR */

#ifndef	PLAY_SOUND
#define		PLAY_SOUND		default_play_sound
#endif	/* PLAY_SOUND */

#ifndef	SET_FONT
#define		SET_FONT		default_set_font
#endif	/* SET_FONT */

#endif	/* __MACHINE__ */
