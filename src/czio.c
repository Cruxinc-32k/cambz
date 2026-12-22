/*
**	File:	io.c
**
**	(C)opyright 1987-1992 InfoTaskforce.
*/

#include	"infocom.h"

#include	<ctype.h>

#define		MAXATTR	10

#define		NORMAL_MODE			((word)0x00)
#define		INVERSE_MODE		((word)0x01)
#define		BOLD_MODE			((word)0x02)
#define		UNDERLINE_MODE		((word)0x04)

#define		INV_BOLD_MODE		((word)0x03)
#define		INV_UNDER_MODE		((word)0x05)
#define		BOLD_UNDER_MODE		((word)0x06)
#define		INV_BOLD_UNDER_MODE	((word)0x07)

static long	vidc[8][MAXATTR];
static word	text_mode = NORMAL_MODE;


/* Dummy entries */
#define	A_NORMAL		0
#define A_HIGH			0
#define A_LOW			0
#define A_ITALIC		0
#define A_UNDERLINE		0
#define A_BLINK			0
#define A_FASTBLINK		0
#define A_REVERSE		0
#define COLOR_BLACK		0
#define COLOR_RED		0
#define COLOR_GREEN		0
#define COLOR_YELLOW	0
#define COLOR_BLUE		0
#define COLOR_MAGENTA	0
#define COLOR_CYAN		0
#define COLOR_WHITE		0

#define A_FGOFFSET		0
#define A_BGOFFSET		0


typedef struct attrtype
{
	char	*attrtok;
	long	attrnum;
} ATYPE;

static ATYPE	vidattrs[] =
{
	{ "normal",	A_NORMAL },
	{ "high",	A_HIGH },
	{ "low",	A_LOW },
	{ "italic",	A_ITALIC },
	{ "underline",	A_UNDERLINE },
	{ "blink",	A_BLINK },
	{ "fastblink",	A_FASTBLINK },
	{ "reverse",	A_REVERSE },
};

static char *
rc_get_token ( pstr )
char	**pstr;
{
	char	*tok ;

	while ( **pstr && isspace( **pstr ) )
		( *pstr )++ ;

	if (!**pstr)
		return 0 ;

	/* read keyword */
	tok = *pstr ;
	while ( **pstr && ! isspace ( **pstr ) )
	{
		if ( isupper ( **pstr ) )
			**pstr = tolower( **pstr ) ;
		( *pstr )++ ;
	}

	return tok;
}

static Void
rc_parse_attr ( attrnum, str )
int		attrnum;
char	*str;
{
	char	*attr ;

	vidc[attrnum][0] = 0 ;

	while ( attr = rc_get_token ( &str ) )
	{
		int	i ;

		for ( i = 0 ; i < sizeof ( vidattrs ) / sizeof ( ATYPE ) ; i++ )
			if ( !strncmp ( attr,vidattrs[i].attrtok,str - attr ) )
				vidc[attrnum][++vidc[attrnum][0]] = vidattrs[i].attrnum ;
	}
}

static Void
default_attrs ()
{

	/* default colors */
	vidc[NORMAL_MODE][0] = 1 ;
	vidc[NORMAL_MODE][1] = A_NORMAL ;

	vidc[INVERSE_MODE][0] = 1 ;
	vidc[INVERSE_MODE][1] = A_REVERSE ;

	vidc[BOLD_MODE][0] = 1 ;
	vidc[BOLD_MODE][1] = A_HIGH ;

	vidc[INV_BOLD_MODE][0] = 2 ;
	vidc[INV_BOLD_MODE][1] = A_REVERSE ;
	vidc[INV_BOLD_MODE][2] = A_HIGH ;

	vidc[UNDERLINE_MODE][0] = 1 ;
	vidc[UNDERLINE_MODE][1] = A_UNDERLINE ;

	vidc[INV_UNDER_MODE][0] = 2 ;
	vidc[INV_UNDER_MODE][1] = A_REVERSE ;
	vidc[INV_UNDER_MODE][2] = A_UNDERLINE ;

	vidc[BOLD_UNDER_MODE][0] = 2 ;
	vidc[BOLD_UNDER_MODE][1] = A_HIGH ;
	vidc[BOLD_UNDER_MODE][2] = A_UNDERLINE ;

	vidc[INV_BOLD_UNDER_MODE][0] = 3 ;
	vidc[INV_BOLD_UNDER_MODE][1] = A_REVERSE ;
	vidc[INV_BOLD_UNDER_MODE][2] = A_HIGH ;
	vidc[INV_BOLD_UNDER_MODE][3] = A_UNDERLINE ;

}

static Void
read_rcfile()
{
	extern int	screen_width ;
	extern int	screen_height ;

	extern long atol();
	extern char *getenv();

	static char default_rcfile[] = RCFILE;
	char	*home = getenv("HOME");
	char	rcfile[BUFSIZ];
	FILE	*rc;

	if (home)
		sprintf(rcfile, "%s/%s", home, default_rcfile);
	else
		strcpy(rcfile, default_rcfile);

	if ( (rc = fopen(rcfile, "r")) || (rc = fopen(RCFILE, "r")) )
	{
		int	attrnum = 0;

		while	(fgets(rcfile, BUFSIZ, rc))
		{
			char	*p = rcfile, *q;
			int	len;

			q = rc_get_token(&p);

			if (*q == '#')
				continue; /* comment character */

			len = p - q;

			if (!strncmp(q, "height", len))
			{
				long	l = atol(p);

				if (l)
					screen_height = (int)l;
			}
			else if (!strncmp(q, "width", len))
			{
				long	l = atol(p);

				if (l)
					screen_width = (int)l;
			}
			else if (!strncmp(q, "attr", len))
				rc_parse_attr(attrnum++, p);
		}
		fclose(rc);
	}
}

Void
print_status ( s_buffer )
byte	s_buffer[] ;
{
	extern Void		PUT_CHAR () ;
	extern Void		GOTO_XY () ;
	extern boolean	debug ;
	extern FILE		*debug_file ;
	extern int		screen_width ;
	extern int		screen_height ;

	byte		*ptr	= s_buffer ;
	int			i		= screen_width ;

	/*
	**	Note:
	**		The variable "ptr" is of type "byte *"
	**		NOT "byte_ptr" - these definitions are
	**		different for MSDOS Compilers ("byte_ptr" is huge).
	*/

	GOTO_XY ( 0,0 ) ;
	PUT_CHAR ( (char)2 ) ;
	while ( i-- )
	{
		if ( debug )
			fprintf ( debug_file,"%c",(char)*ptr ) ;
		out_char ( (char)*ptr++ ) ;
	}
	PUT_CHAR ( (char)1 ) ;
	GOTO_XY ( 0,screen_height-1 ) ;
}

Void
display ( s )
char	*s ;
{
	Void	PUT_CHAR () ;

	while ( *s != '\0' )
		PUT_CHAR ( *s++ ) ;
}

Void
raw_display ( s )
char	*s ;
{
	/*
	**	"raw_display ()" must be used to print ANSI_ESCAPE sequences
	**	since we want these strings printed regardless of the state of
	**	"enable_screen". If "display ()" is used, then the "PUT_CHAR" routine
	**	will be called to print each character of the string - which will
	**	only happen if "enable_screen" is true.
	*/

	printf ( s ) ;
}

char	hex_string[] =	{
							'0','1','2','3','4','5','6','7',
							'8','9','A','B','C','D','E','F'
						} ;

Void
hex_digit ( n,level )
word	n ;
int		level ;
{
	Void	PUT_CHAR () ;

	if ( level < 4 )
	{
		hex_digit ( n/16,level+1 ) ;
		PUT_CHAR ( hex_string[n % 16] ) ;
	}
}

Void
hex_display ( n )
word	n ;
{
	hex_digit ( n,0 ) ;
}

byte
read_char ()
{
	extern boolean	echo_in ;
	extern boolean	enhanced ;
	extern boolean	own_keys ;
	Void			PUT_CHAR () ;

	byte			ch ;
	int				in ;

	/*
	**	CambZ: "own_keys" when the keys are read from the keyboard and
	**	echoed here in any version, as on Panos: a version 3 game would
	**	read standard input, which in a command file is the file.
	*/

	if ( enhanced || own_keys )
	{
		/*
		**	CambZ: a key outside ASCII, such as a cursor key, would end
		**	the line ("read_line ()"), and a control character such as
		**	ESCAPE would go into it, so they are ignored here. A
		**	backspace is echoed by "read_line ()", only if there is a
		**	character to rub out.
		*/

		while ((( in = cz_input_char ( TRUE )) != EOF )
			&& (( in >= 0x80 ) || (( in < ' ' ) && ( in != '\r' )
				&& ( in != '\n' ) && ( in != '\b' ))))
			;
		if ( in == EOF )
		{
			/*
			**	If input is from file, handle EOF
			*/

			ch = '\n' ;
			quit () ;
		}
		else
			ch = (byte)(in & 0xFF) ;
		if ( ch == '\r' )
			ch = '\n' ;
		if ( ch != '\b' )
			PUT_CHAR ( ch ) ;
	}
	else
	{
		if (( in = cz_input_char ( FALSE )) == EOF )
		{
			/*
			**	If input is from file, handle EOF
			*/

			ch = '\n' ;
			quit () ;
		}
		else
			ch = (byte)(in & 0xFF) ;
		if ( echo_in )
			putchar ( ch ) ;
	}
	script_char ( ch ) ;
	return ( ch ) ;
}

/*
**	CambZ: the next character of input, or EOF. In batch mode with "-i FILE"
**	it comes from the file; otherwise from GET_CH if "raw" (a single key,
**	unechoed, where the platform has one), or getchar.
*/

int
cz_input_char ( raw )
boolean		raw ;
{
	extern FILE		*batch_input ;
	Void			FLUSH_IO () ;

	FLUSH_IO () ;
	if ( batch_input != (FILE *)0 )
		return ( getc ( batch_input ) ) ;
	if ( raw )
		return ( GET_CH () ) ;
	return ( getchar () ) ;
}

Void
out_char ( c )
char	c ;
{
	extern boolean	enhanced ;
	extern boolean	windowing_enabled ;
	extern word		current_window ;
	extern word		window_height ;
	extern boolean	enable_screen ;
	extern int		screen_height ;
	extern int		linecount ;
	Void	PUT_CHAR () ;
	
	script_char ( c ) ;
	PUT_CHAR ( c ) ;
	if (( enable_screen ) && ( c == '\n' ))
	{
		if ( enhanced )
		{
			if ( windowing_enabled == FALSE )
			{
				if ( linecount++ >= screen_height - 4 )
				{
					more () ;
					linecount = 0 ;
				}
				return ;
			}
			if (( windowing_enabled == TRUE ) && ( current_window == 0 ))
			{
				if ( linecount++ >= screen_height - (int)window_height - 4 )
				{
					more () ;
					linecount = 0 ;
				}
				return ;
			}
		}
		else
		{
			if ( linecount++ >= screen_height - 4 )
			{
				more () ;
				linecount = 0 ;
			}
		}
	}
}

Void
more ()
{
	extern boolean	no_more ;

	int				in ;

	if ( !no_more )
	{
		display ( "[MORE]" ) ;
		in = cz_input_char ( TRUE ) ;
		display ( "\b\b\b\b\b\b      \b\b\b\b\b\b" ) ;
	}
}

word
allocate ( max_blocks,save_blocks )
word	max_blocks ;
word	save_blocks ;
{
	/*
	**	This routine allocates a page_table with 'max_blocks + 1' entries.
	**	This is because the page table needs one entry more than the number
	**	of allocated blocks. If it fails to allocate a table for the maximum
	**	number of blocks required, then it returns 0 - if it cannot allocate
	**	enough space for this table, then there will not be enough memory for
	**	a workable interpreter ... there isn't much point in trying to allocate
	**	a smaller table.
	**
	**	It then tries to allocate a contiguous block of memory
	**	that is at least 'max_blocks * BLOCK_SIZE' bytes long. If one
	**	is not available, 'BLOCK_SIZE' is continually subtracted from
	**	this amount, and it tries again.
	*/

	extern byte_ptr			base_ptr ;
	extern byte_ptr			saved_context ;
	extern page_table_ptr	strt_page_table ;

	long					size ;

	size = ((long)max_blocks + 1 ) * sizeof ( page_table_t ) ;
	if ((strt_page_table = (page_table_ptr) MALLOC(size)) == (page_table_ptr)0)
	{
		saved_context = (byte_ptr)0 ;
		base_ptr = (byte_ptr)0 ;
		return ( (word)0 ) ;
	}
	size = (long)save_blocks * BLOCK_SIZE ;
	if (( saved_context = (byte_ptr) MALLOC(size) ) == (byte_ptr)0 )
	{
		base_ptr = (byte_ptr)0 ;
		return ( (word)0 ) ;
	}
	size = (long)max_blocks * BLOCK_SIZE ;
	while ((size != 0) && ((base_ptr = (byte_ptr) MALLOC(size)) == (byte_ptr)0))
		size -= BLOCK_SIZE ;
	return ((word)(( size / (long)BLOCK_SIZE ) & 0xFFFF)) ;
}

Void
deallocate ()
{
	extern byte_ptr			base_ptr ;
	extern page_table_ptr	strt_page_table ;

	if ( base_ptr != (byte_ptr)0 )
	{
		FREE ( base_ptr ) ;
		base_ptr = (byte_ptr)0 ;
	}
	if ( strt_page_table != (page_table_ptr)0 )
	{
		FREE ( strt_page_table ) ;
		strt_page_table = (page_table_ptr)0 ;
	}
}

Void
seed_random ()
{
	/*
	**	This routine seeds the random number generator.
	*/

	extern word		random1 ;
	extern word		random2 ;

	extern boolean	batch ;

	if ( batch )
	{
		/*
		**	CambZ: the same every time, so that a transcript can be checked.
		*/

		random1 = 0x1987 ;
		random2 = 0x0623 ;
		return ;
	}
	random1 = (word)((TIME_FUNCTION >> 16) & 0xFFFF) ;
	random2 = (word)TIME_FUNCTION ;
}

/*
**	Default Signal Trapping Routine.
*/

/*ARGSUSED*/
Void
default_signal_init ( sig_action )
int		sig_action ;
{
	/*
	**	Do nothing ...
	*/
}

/*ARGSUSED*/
Void
default_signal_quit ( sig_action )
int		sig_action ;
{
	/*
	**	Do nothing ...
	*/
}

/*ARGSUSED*/
Void
signal_shit ( action )
int		action ;
{
	extern int	sig_async ;
	extern int	sig_action ;

	switch ( sig_async )
	{
		case SH_INIT:
						/*
						**	Close I/O, files and memory.
						**	"main ()" will call "SIG_QUIT ()".
						*/

						sig_action |= ( SH_CLOSE | SH_IO ) ;
						break ;
		case SH_NORMAL:
						/*
						**	Close I/O, files and memory. Do it NOW !
						*/

						SIGNAL_QUIT ( sig_action | SH_CLOSE | SH_IO ) ;
						break ;
		case SH_NO_IO:
						/*
						**	Close files and memory only. Do it NOW !
						*/

						SIGNAL_QUIT ( sig_action | SH_CLOSE ) ;
						break ;
		default:
						break ;
	}
}

/*ARGSUSED*/
Void
signal_chit ( action )
int		action ;
{
	extern int	sig_action ;

	/*
	**	Request a core dump.
	*/

	sig_action |= SH_COREDUMP ;
	signal_shit ( 0 ) ;
}

/*
**	Default I/O Routines.
*/

Void
null_io ()
{
	/*
	**	Do nothing ...
	*/
}

/*
**	CambZ: send the output held back, before waiting for input.
*/

Void
default_flush ()
{
	fflush ( stdout ) ;
}

Void
default_putchar ( c )
char	c ;
{
	extern boolean	enable_screen ;

	switch ( c )
	{
		case 1:
		case 2:
		case 3:
		case 4:
		case 5:
				/*
				**	Special Text Modes.
				*/

				break ;
		case 0:
				c = ' ' ;

				/*
				**	Fall Through ...
				*/

		default:
				if ( enable_screen )
					putchar ( c ) ;
				break ;
	}
}

Void
default_goto_xy ( x,y )
int		x,y ;
{
	out_char ( '\n' ) ;
}

int
default_get_x ()
{
	return ( 0 ) ;
}

int
default_get_y ()
{
	extern int	screen_height ;

	return ( screen_height - 1 ) ;
}

/*
**	The Enhanced Windowing Default I/O Functions.
*/

/*ARGSUSED*/
Void
default_use_window ( the_window )
word	the_window ;
{
	/*
	**	Do nothing ...
	*/
}

/*ARGSUSED*/
Void
default_erase_window ( top_of_window,bottom_of_window )
word	top_of_window ;
word	bottom_of_window ;
{
	/*
	**	Do nothing ...
	*/
}

int		saved_cursor_x ;
int		saved_cursor_y ;

Void
default_save_cursor ()
{
	extern int	saved_cursor_x ;
	extern int	saved_cursor_y ;

	saved_cursor_x = GET_X () ;
	saved_cursor_y = GET_Y () ;
}

Void
default_restore_cursor ()
{
	Void		GOTO_XY () ;

	extern int	saved_cursor_x ;
	extern int	saved_cursor_y ;

	GOTO_XY ( saved_cursor_x,saved_cursor_y ) ;
}

/*ARGSUSED*/
Void
default_play_sound ( sound,action,volume,param4 )
word	sound ;
word	action ;
word	volume ;
word	param4 ;
{
	/*
	**	Note:
	**			In the Amiga Standard Series Executor, a sound opcode ($35)
	**			was added for the "Lurking Horror" game.
	**
	**			In the PLUS series games, only param_stack[1] is used. In this
	**			case, the only legal values for param_stack[1] are 1 and 2.
	**
	**			The following more general form is used in the ADVANCED games:
	**
	**				This function can have upto 4 parameters. They have the
	**				following meaning:
	**									parameter 1 -> sound number to play,
	**									parameter 2 -> action to perform,
	**									parameter 3 -> volume to play sound at,
	**									parameter 4 -> ?
	**
	**				If there is only one parameter, then parameter 1 indicates
	**				the number of beeps ( control-G character ) to make.
	**				If there are two or more parameters, then the action
	**				argument has the following values:
	**
	**									action = 2 -> play sound file,
	**									action = 3 -> stop playing sound file,
	**									action = 4 -> free sound resources.
	**
	**				If there are three or more parameters, the volume parameter
	**				is a value between 1 and 8, representing the volume to play
	**				the sound at.
	*/

	while ( sound != 0 )		/* CambZ: not x--, see PORTING.md */
	{
		--sound ;
		PUT_CHAR ( BELL ) ;
	}
}

/*ARGSUSED*/
Void
default_set_font ( new_font )
word	new_font ;
{
	/*
	**	Do nothing ...
	*/
}

/*
**	The PLUS Series Default I/O Functions.
*/

int
default_get_ch ()
{
	return ( getchar () ) ;
}

int
default_kbd_hit ()
{
	return ( TRUE ) ;
}

/*
**	Lightspeed C Version 2.01 I/O Routines.
**
**	Only compiled if LSC is defined.
*/


/*
**	MICROSOFT C I/O Routines
**
**	Only compiled if MSC defined.
*/


/*
**	TURBO C I/O Routines
**
**	Only compiled if TURBOC defined.
*/



/*
**	MSDOS Signal Handling Routines.
*/


/*
**	ANSI_ESCAPE I/O Routines.
**
**	Only compiled if ANSI_ESCAPE is defined.
*/


/*
**	UNIX I/O Routines.
**
**	Only compiled if UNIX is defined.
*/


/*
**	TERMCAP I/O Routines.
**
**	Only compiled if TERMCAP is defined.
*/


/*
**	TERMINFO I/O Routines.
**
**	Only compiled if TERMINFO is defined.
*/


/*
**	CURSES I/O Routines.
**
**	Only compiled if CURSES is defined.
*/


/*
**	THINK C Version 4.0 I/O Routines.
**
**	Only compiled if THINKC is defined.
*/


/*
**	Generic Amiga I/O Routines.
**
**	Only compiled if AMIGAOS is defined.
*/

/*
**	CambZ: Panos I/O Routines.
**
**	Only compiled if HOST is not defined.
**
**	The screen is driven through the device "rawvdu:", which passes the
**	VDU drivers' control codes on; standard output and "vdu:" show them
**	as "[16]" and so on. The keyboard is read with the host's OSBYTE
**	calls, and the clock is Panos's "BinaryTime".
**
**	The upper and lower windows are VDU text windows, so the VDU drivers
**	scroll the lower window by themselves. In versions 1 to 3 the status
**	line is the upper window, the screen's first line. A line typed in
**	versions 1 to 3 is read by Panos, with its echo and editing; versions
**	4 and 5 read single keys, with the cursor and function keys turned
**	into codes, and echo them here.
**
**	In batch mode ("-b") every routine is the default one, writing to
**	standard output, so that a transcript can be compared with the host's.
*/

#ifndef	HOST

extern int		OSByte () PANOS_ASM ;
extern int		BinaryTime () PANOS_ASM ;
extern int		LoadFile () PANOS_ASM ;

#define		PANOS_MODE			0		/* MODE 0: no gaps between the lines */
#define		PANOS_COLUMNS		80		/* the screen's width */
#define		PANOS_ROWS			32		/* and height */
#define		PANOS_FKEYS			0xC0	/* the code of f0 */

static FILE		*panos_vdu		= (FILE *)0 ;
static boolean	panos_screen	= FALSE ;	/* the screen is the VDU's */
static boolean	panos_keys		= FALSE ;	/* cursor and function keys give codes */
static boolean	panos_inverse	= FALSE ;
static boolean	panos_upper		= FALSE ;	/* in the upper window */
static int		panos_top		= -1 ;		/* the text window set, -1 if none */
static int		panos_bottom	= -1 ;
static boolean	panos_title_up	= FALSE ;	/* the title is on the screen */
static int		panos_x			= -1 ;		/* the cursor on the screen, as */
static int		panos_y			= -1 ;		/* far as known: -1 if not */

static Void		panos_begin () ;
static Void		panos_end_title () ;
static boolean	panos_title () ;

static Void
panos_vdu2 ( a,b )
int		a ;
int		b ;
{
	putc ( a,panos_vdu ) ;
	putc ( b,panos_vdu ) ;
}

static Void
panos_colours ( inverse )
boolean	inverse ;
{
	if ( inverse )
	{
		panos_vdu2 ( 17,0 ) ;
		panos_vdu2 ( 17,129 ) ;
	}
	else
	{
		panos_vdu2 ( 17,1 ) ;
		panos_vdu2 ( 17,128 ) ;
	}
}

/*
**	The first line of the lower window.
*/

static int
panos_lower_top ()
{
	extern boolean	windowing_enabled ;
	extern word		window_height ;
	extern word		top_screen_line ;
	extern int		screen_height ;

	int				top ;

	top = (int)top_screen_line ;
	if ( windowing_enabled )
		top += (int)window_height ;
	if ( top > screen_height - 1 )
		top = screen_height - 1 ;
	return ( top ) ;
}

/*
**	Where the cursor is on the screen. The VDU drivers count from the
**	top left-hand corner of the text window.
*/

static Void
panos_cursor ( x,y )
int		*x ;
int		*y ;
{
	unsigned int	r1 ;
	unsigned int	r2 ;
	int				cbit ;

	fflush ( panos_vdu ) ;
	OSByte ( &r1,&r2,&cbit,134,0,0 ) ;
	*x = (int)r1 ;
	*y = (int)r2 ;
	if ( panos_top > 0 )
		*y += panos_top ;
	panos_x = *x ;
	panos_y = *y ;
}

/*
**	Make lines "top" to "bottom" the text window, keeping the cursor where
**	it is on the screen if it is in the window, or else putting it on the
**	nearest line of the window.
*/

static Void
panos_window ( top,bottom )
int		top ;
int		bottom ;
{
	int		x ;
	int		y ;

	if (( top == panos_top ) && ( bottom == panos_bottom ))
		return ;
	if ( panos_top >= 0 )
		panos_cursor ( &x,&y ) ;
	else
	{
		x = 0 ;
		y = bottom ;
	}
	if ( y < top )
		y = top ;
	if ( y > bottom )
		y = bottom ;
	putc ( 28,panos_vdu ) ;
	panos_vdu2 ( 0,bottom ) ;
	panos_vdu2 ( PANOS_COLUMNS - 1,top ) ;
	putc ( 31,panos_vdu ) ;
	panos_vdu2 ( x,y - top ) ;
	panos_top = top ;
	panos_bottom = bottom ;
	panos_x = x ;
	panos_y = y ;
}

/*
**	Make the text window the upper or the lower window, as they are now.
*/

static Void
panos_select ()
{
	extern int	screen_height ;

	int			lower_top ;

	lower_top = panos_lower_top () ;
	if ( panos_upper && ( lower_top > 0 ))
		panos_window ( 0,lower_top - 1 ) ;
	else
		panos_window ( lower_top,screen_height - 1 ) ;
}

/*
**	Erase the rectangle from column "left" of line "top" to the right of
**	the screen and line "bottom", by making it a text window and clearing
**	that. The text window is set again when next needed.
*/

static Void
panos_erase ( left,top,bottom )
int		left ;
int		top ;
int		bottom ;
{
	if ( panos_inverse )
		panos_colours ( FALSE ) ;
	putc ( 28,panos_vdu ) ;
	panos_vdu2 ( left,bottom ) ;
	panos_vdu2 ( PANOS_COLUMNS - 1,top ) ;
	putc ( 12,panos_vdu ) ;
	putc ( 26,panos_vdu ) ;
	panos_top = -1 ;
	panos_bottom = -1 ;
	panos_x = -1 ;
	panos_y = -1 ;
	if ( panos_inverse )
		panos_colours ( TRUE ) ;
}

/*
**	Cursor and function keys as codes (OSBYTE 4 and 225), or as Panos's
**	line editor wants them.
*/

static Void
panos_set_keys ( codes )
boolean	codes ;
{
	unsigned int	r1 ;
	unsigned int	r2 ;
	int				cbit ;

	if ( codes )
	{
		OSByte ( &r1,&r2,&cbit,4,1,0 ) ;
		OSByte ( &r1,&r2,&cbit,225,PANOS_FKEYS,0 ) ;
	}
	else
	{
		OSByte ( &r1,&r2,&cbit,4,0,0 ) ;
		OSByte ( &r1,&r2,&cbit,225,1,0 ) ;
	}
	panos_keys = codes ;
}

Void
panos_init_io ()
{
	extern boolean	batch ;
	extern boolean	own_keys ;
	extern int		screen_width ;
	extern int		screen_height ;

	unsigned int	r1 ;
	unsigned int	r2 ;
	int				cbit ;

	if ( batch )
		return ;
	if (( panos_vdu = fopen ( "rawvdu:","w" )) == (FILE *)0 )
	{
		printf ( "Cannot open rawvdu:, so the screen is standard output.\n" ) ;
		return ;
	}
	panos_screen = TRUE ;
	own_keys = TRUE ;
	screen_width = PANOS_COLUMNS ;
	screen_height = PANOS_ROWS ;

	/*
	**	ESCAPE is an ordinary key, 27, until the end: Panos would end
	**	the program with "Fatal event: Escape", leaving the text window
	**	and the keys as they were set here.
	*/

	OSByte ( &r1,&r2,&cbit,229,1,0 ) ;

	/*
	**	The title stays up while the story loads (this is called before
	**	the story is opened), until the game first uses the screen.
	*/

	if ( panos_title () )
		panos_title_up = TRUE ;
	else
		panos_begin () ;
}

/*
**	The screen's mode, and the cursor at the bottom of the lower window.
*/

static Void
panos_begin ()
{
	extern int		screen_height ;

	panos_title_up = FALSE ;
	panos_vdu2 ( 22,PANOS_MODE ) ;
	panos_colours ( FALSE ) ;
	panos_top = -1 ;
	panos_bottom = -1 ;
	panos_upper = FALSE ;
	panos_select () ;
	putc ( 31,panos_vdu ) ;
	panos_vdu2 ( 0,screen_height - 1 - panos_top ) ;
}

/*
**	The game has loaded and is about to use the screen: the title stays
**	up, to be looked at, until SPACE is pressed (or ESCAPE, which is
**	acknowledged), with a line saying so on its bottom row, white on
**	black, over the picture.
*/

#define		PANOS_CONTINUE		"Press SPACE BAR to continue."

static Void
panos_end_title ()
{
	unsigned int	r1 ;
	unsigned int	r2 ;
	int				cbit ;

	putc ( 31,panos_vdu ) ;
	panos_vdu2 ( ( PANOS_COLUMNS - (int)strlen ( PANOS_CONTINUE )) / 2,PANOS_ROWS - 1 ) ;
	fputs ( PANOS_CONTINUE,panos_vdu ) ;
	panos_flush () ;
	OSByte ( &r1,&r2,&cbit,21,0,0 ) ;		/* forget keys pressed while it loaded */
	for ( ;; )
	{
		OSByte ( &r1,&r2,&cbit,129,0xFF,0x7F ) ;
		if ( cbit )
		{
			OSByte ( &r1,&r2,&cbit,126,0,0 ) ;
			break ;
		}
		if (( r2 == 0 ) && (( r1 & 0xFF ) == ' ' ))
			break ;
	}
	panos_begin () ;
}

/*
**	The title. A story may have its own picture beside it, the story's
**	name with the type "-pic": "adfs::0.$.games.advent-dat" has
**	"adfs::0.$.games.advent-pic". On DFS, which has no directory for the
**	type "-pic", a game's disc has its picture as "title-dat", which is
**	looked for beside the story next. Without either, CambZ's own picture
**	is used, "title-dat" beside the program. FALSE if there is none.
*/

static boolean	panos_load_title () ;
static boolean	panos_title_beside () ;

static boolean
panos_title ()
{
	extern char		*program_path ;
	extern char		*story_path ;

	char			title_filepath[256] ;
	char			*hyphen ;
	register int	i ;

	/*
	**	"story_path" is the story's name as typed, such as
	**	"dfs::1.advent-dat", "adfs::0.$.games.advent-dat" or "advent".
	*/

	if (( story_path != (char *)0 ) && ( strlen ( story_path ) <= 200 ))
	{
		strcpy ( title_filepath,story_path ) ;
		hyphen = (char *)0 ;
		for ( i = 0 ; title_filepath[i] != '\0' ; i++ )
		{
			if (( title_filepath[i] == '.' ) || ( title_filepath[i] == ':' ))
				hyphen = (char *)0 ;
			else if ( title_filepath[i] == '-' )
				hyphen = &title_filepath[i] ;
		}
		if ( hyphen != (char *)0 )
			*hyphen = '\0' ;
		strcat ( title_filepath,"-pic" ) ;
		if ( panos_load_title ( title_filepath ) )
			return ( TRUE ) ;
		if ( panos_title_beside ( story_path ) )
			return ( TRUE ) ;
	}

	/*
	**	"program_path" is the program's name as typed, such as
	**	"adfs::0.$.cambz.cambz", or "cambz".
	*/

	return ( panos_title_beside ( program_path ) ) ;
}

/*
**	Draws "title-dat" from the directory of the named file: for
**	"dfs::1.advent-dat", "dfs::1.title-dat"; for "advent-dat", or no
**	name, "title-dat" in the current directory.
*/

static boolean
panos_title_beside ( filepath )
char	*filepath ;
{
	char			title_filepath[256] ;
	char			*leaf ;
	register int	i ;

	leaf = title_filepath ;
	if ( filepath != (char *)0 )
	{
		if ( strlen ( filepath ) > 200 )
			return ( FALSE ) ;
		strcpy ( title_filepath,filepath ) ;
		for ( i = 0 ; title_filepath[i] != '\0' ; i++ )
			if (( title_filepath[i] == '.' ) || ( title_filepath[i] == ':' ))
				leaf = &title_filepath[i + 1] ;
	}
	strcpy ( leaf,"title-dat" ) ;
	return ( panos_load_title ( title_filepath ) ) ;
}

/*
**	Draws a title from the named file. It holds the codes that draw the
**	picture, for the VDU drivers, compressed by "tools/make-title.py". It
**	begins with two lengths, two bytes each, lowest first: the codes
**	compressed, which follow, and the codes. They are compressed with
**	LZSS: a flag byte for each eight items, its bits from the lowest saying
**	whether each is a byte as it is (0) or a copy (1) of two bytes, 12 bits
**	of distance back less 1 and 4 of length less 3. The codes change the
**	mode and hide the picture until it is whole; this only expands them and
**	sends them on.
**
**	The file is read in one go, expanded in memory and sent in one write:
**	the host takes the codes a byte at a time (one OSWRCH each), and it
**	waits for the 32016 while it has none. FALSE if there is no such file.
*/

#define		TITLE_MAX			32768	/* the largest title file */

static boolean
panos_load_title ( title_filepath )
char	*title_filepath ;
{
	unsigned char	*in ;
	unsigned char	*out ;
	int				in_length ;
	int				out_length ;
	register int	i ;
	register int	o ;
	register int	flags ;
	register int	bit ;
	register int	length ;
	register int	from ;

	/*
	**	Panos's "LoadFile" reads the whole file in one go (one OSFILE on
	**	the host), where "fread" took 0.9 ms a byte. Its name is a STRING,
	**	passed as the characters and their number.
	*/

	if (( in = (unsigned char *)MALLOC ( (long)TITLE_MAX )) == (unsigned char *)0 )
		return ( FALSE ) ;
	if ( LoadFile ( title_filepath,strlen ( title_filepath ),TITLE_MAX,(char *)in ) < 0 )
	{
		FREE ( in ) ;
		return ( FALSE ) ;
	}
	in_length = (int)in[0] | ( (int)in[1] << 8 ) ;
	out_length = (int)in[2] | ( (int)in[3] << 8 ) ;
	if (( in_length + 4 > TITLE_MAX )
		|| (( out = (unsigned char *)MALLOC ( (long)out_length )) == (unsigned char *)0 ))
	{
		FREE ( in ) ;
		return ( FALSE ) ;
	}
	in_length += 4 ;

	i = 4 ;
	o = 0 ;
	while (( i < in_length ) && ( o < out_length ))
	{
		flags = in[i++] ;
		for ( bit = 0 ; ( bit < 8 ) && ( i < in_length ) ; bit++ )
		{
			if ( flags & ( 1 << bit ))
			{
				if ( i + 1 >= in_length )
					break ;
				from = o - ((( (int)in[i] << 4 ) | ( (int)in[i + 1] >> 4 )) + 1 ) ;
				length = ( (int)in[i + 1] & 15 ) + 3 ;
				i += 2 ;
				if (( from < 0 ) || ( o + length > out_length ))
					break ;
				while ( length != 0 )
				{
					out[o++] = out[from++] ;
					--length ;
				}
			}
			else
			{
				if ( o >= out_length )
					break ;
				out[o++] = in[i++] ;
			}
		}
	}
	FREE ( in ) ;
	fwrite ( (char *)out,1,o,panos_vdu ) ;
	fflush ( panos_vdu ) ;
	FREE ( out ) ;
	return ( TRUE ) ;
}


Void
panos_exit_io ()
{
	extern int	screen_height ;

	unsigned int	r1 ;
	unsigned int	r2 ;
	int				cbit ;

	if ( panos_keys )
		panos_set_keys ( FALSE ) ;
	if ( panos_title_up )
		panos_begin () ;
	if ( panos_screen )
	{
		OSByte ( &r1,&r2,&cbit,229,0,0 ) ;
		panos_colours ( FALSE ) ;
		putc ( 26,panos_vdu ) ;
		putc ( 31,panos_vdu ) ;
		panos_vdu2 ( 0,screen_height - 1 ) ;
		panos_vdu2 ( 13,10 ) ;
		fclose ( panos_vdu ) ;
		panos_vdu = (FILE *)0 ;
		panos_screen = FALSE ;
	}
}

Void
panos_flush ()
{
	fflush ( stdout ) ;
	if ( panos_screen )
		fflush ( panos_vdu ) ;
}

/*
**	The cursor has moved on by a character ("step" 1) or to the next
**	line (-1), as the VDU drivers move it in the text window.
*/

static Void
panos_moved ( step )
int		step ;
{
	if (( panos_x < 0 ) || ( panos_top < 0 ))
		return ;
	if ( step > 0 )
		++panos_x ;
	if (( step < 0 ) || ( panos_x >= PANOS_COLUMNS ))
	{
		panos_x = 0 ;
		if ( panos_y < panos_bottom )
			++panos_y ;
	}
}

/*
**	TRUE if the next character goes in the last column of the text
**	window's last line, where the VDU drivers would scroll the window as
**	soon as it was written, and there is a line below the window to
**	borrow. Only the upper window is written there: the lower window's
**	lines are wrapped a column short.
*/

static boolean
panos_corner ()
{
	extern int	screen_height ;

	return ( panos_upper && ( panos_top >= 0 )
		&& ( panos_x == PANOS_COLUMNS - 1 ) && ( panos_y == panos_bottom )
		&& ( panos_bottom < screen_height - 1 )) ;
}

/*
**	Write "ch" in the last column of the text window's last line: make
**	the window a line deeper, so that the cursor moves on to that line
**	and not the window up, and then make it as it was, with the cursor
**	back on the character.
*/

static Void
panos_last_column ( ch )
int		ch ;
{
	putc ( 28,panos_vdu ) ;
	panos_vdu2 ( 0,panos_bottom + 1 ) ;
	panos_vdu2 ( PANOS_COLUMNS - 1,panos_top ) ;
	putc ( 31,panos_vdu ) ;
	panos_vdu2 ( PANOS_COLUMNS - 1,panos_y - panos_top ) ;
	putc ( ch,panos_vdu ) ;
	putc ( 28,panos_vdu ) ;
	panos_vdu2 ( 0,panos_bottom ) ;
	panos_vdu2 ( PANOS_COLUMNS - 1,panos_top ) ;
	putc ( 31,panos_vdu ) ;
	panos_vdu2 ( PANOS_COLUMNS - 1,panos_y - panos_top ) ;
}

Void
panos_putchar ( c )
char	c ;
{
	extern boolean	enable_screen ;
	extern int		screen_height ;

	int				lower_top ;
	int				ch ;

	if ( ! panos_screen )
	{
		default_putchar ( c ) ;
		return ;
	}
	if ( panos_title_up )
		panos_end_title () ;

	/*
	**	The windows may have changed since the text window was set.
	*/

	lower_top = panos_lower_top () ;
	if ( panos_upper && ( lower_top > 0 ))
	{
		if (( panos_top != 0 ) || ( panos_bottom != lower_top - 1 ))
			panos_select () ;
	}
	else
	{
		if (( panos_top != lower_top ) || ( panos_bottom != screen_height - 1 ))
			panos_select () ;
	}

	ch = (int)c & 0xFF ;
	switch ( ch )
	{
		case 1:
				/*
				**	Normal text.
				*/

				panos_inverse = FALSE ;
				panos_colours ( FALSE ) ;
				break ;
		case 2:
				/*
				**	Inverse text. Bold (3) and underlined (5) text are
				**	shown as normal: MODE 0 has two colours.
				*/

				panos_inverse = TRUE ;
				panos_colours ( TRUE ) ;
				break ;
		case 3:
		case 4:
		case 5:
				break ;
		default:
				if ( ! enable_screen )
					break ;
				if ( ch == 0 )
					ch = ' ' ;
				if ( ch == '\n' )
				{
					panos_vdu2 ( 13,10 ) ;
					panos_moved ( -1 ) ;
				}
				else if ( ch == '\b' )
				{
					putc ( 127,panos_vdu ) ;
					panos_x = -1 ;
				}
				else if ( ch == BELL )
					putc ( 7,panos_vdu ) ;
				else if ((( ch >= ' ' ) && ( ch < 127 )) || ( ch >= 128 ))
				{
					if ( ch >= 128 )
						ch = '?' ;
					if ( panos_corner () )
						panos_last_column ( ch ) ;
					else
					{
						putc ( ch,panos_vdu ) ;
						panos_moved ( 1 ) ;
					}
				}
				break ;
	}
}

Void
panos_goto_xy ( x,y )
int		x,y ;
{
	extern int	screen_width ;
	extern int	screen_height ;

	if ( ! panos_screen )
	{
		default_goto_xy ( x,y ) ;
		return ;
	}
	if ( panos_title_up )
		panos_end_title () ;
	if ( x < 0 )
		x = 0 ;
	if ( x > screen_width - 1 )
		x = screen_width - 1 ;
	if ( y < 0 )
		y = 0 ;
	if ( y > screen_height - 1 )
		y = screen_height - 1 ;
	panos_upper = ( y < panos_lower_top () ) ;
	panos_select () ;
	if ( y < panos_top )
		y = panos_top ;
	if ( y > panos_bottom )
		y = panos_bottom ;
	putc ( 31,panos_vdu ) ;
	panos_vdu2 ( x,y - panos_top ) ;
	panos_x = x ;
	panos_y = y ;
}

int
panos_get_x ()
{
	int		x ;
	int		y ;

	if ( ! panos_screen )
		return ( default_get_x () ) ;
	if ( panos_title_up )
		panos_end_title () ;
	panos_select () ;
	panos_cursor ( &x,&y ) ;
	return ( x ) ;
}

int
panos_get_y ()
{
	int		x ;
	int		y ;

	if ( ! panos_screen )
		return ( default_get_y () ) ;
	if ( panos_title_up )
		panos_end_title () ;
	panos_select () ;
	panos_cursor ( &x,&y ) ;
	return ( y ) ;
}

Void
panos_use_window ( the_window )
word	the_window ;
{
	if ( ! panos_screen )
		return ;
	if ( panos_title_up )
		panos_end_title () ;
	panos_upper = ( (int)the_window == 1 ) ;
	panos_select () ;
}

Void
panos_erase_to_eoln ()
{
	int		x ;
	int		y ;

	if ( ! panos_screen )
		return ;
	if ( panos_title_up )
		panos_end_title () ;
	panos_select () ;
	panos_cursor ( &x,&y ) ;
	panos_erase ( x,y,y ) ;
	panos_goto_xy ( x,y ) ;
}

Void
panos_erase_window ( top_of_window,bottom_of_window )
word	top_of_window ;
word	bottom_of_window ;
{
	/*
	**	Erase the lines from "top_of_window" to the line above
	**	"bottom_of_window", and leave the cursor at the top left-hand
	**	corner of them.
	*/

	int		top ;
	int		bottom ;

	if ( ! panos_screen )
		return ;
	if ( panos_title_up )
		panos_end_title () ;
	top = (int)top_of_window ;
	bottom = (int)bottom_of_window - 1 ;
	if ( bottom < top )
		return ;
	panos_erase ( 0,top,bottom ) ;
	panos_goto_xy ( 0,top ) ;
}

/*
**	Wait for a key and return it, without echo: RETURN as '\r', DELETE as
**	'\b', and the cursor keys and f1 to f9 as the Z-machine's codes 129 to
**	132 and 133 to 141 (f0 is f10, 142). ESCAPE is 27 ("panos_init_io ()"
**	made it a key; an escape condition is acknowledged and taken for it
**	too). COPY is ignored.
*/

int
panos_get_ch ()
{
	extern boolean	enhanced ;

	unsigned int	r1 ;
	unsigned int	r2 ;
	int				cbit ;
	int				ch ;

	if ( panos_title_up )
		panos_end_title () ;
	panos_flush () ;
	if ( ! panos_keys )
		panos_set_keys ( TRUE ) ;
	for ( ;; )
	{
		OSByte ( &r1,&r2,&cbit,129,0xFF,0x7F ) ;
		if ( cbit )
		{
			/*
			**	ESCAPE: acknowledge it.
			*/

			OSByte ( &r1,&r2,&cbit,126,0,0 ) ;
			return ( 27 ) ;
		}
		if ( r2 != 0 )
			continue ;
		ch = (int)( r1 & 0xFF ) ;
		switch ( ch )
		{
			case 13:	return ( '\r' ) ;
			case 127:	return ( '\b' ) ;
			case 139:	return ( 129 ) ;	/* up */
			case 138:	return ( 130 ) ;	/* down */
			case 136:	return ( 131 ) ;	/* left */
			case 137:	return ( 132 ) ;	/* right */
			case 135:	continue ;			/* COPY */
		}
		if ( ch == PANOS_FKEYS )
			return ( 142 ) ;
		if (( ch > PANOS_FKEYS ) && ( ch <= PANOS_FKEYS + 9 ))
			return ( ch - PANOS_FKEYS - 1 + 133 ) ;
		if ( ch < 128 )
			return ( ch ) ;
	}
}

int
panos_kbd_hit ()
{
	extern boolean	enhanced ;

	unsigned int	r1 ;
	unsigned int	r2 ;
	int				cbit ;

	panos_flush () ;
	if ( ! panos_keys )
		panos_set_keys ( TRUE ) ;
	OSByte ( &r1,&r2,&cbit,128,255,0 ) ;
	return ( ( r1 & 0xFF ) != 0 ) ;
}

/*
**	The time in centiseconds. It goes back to zero every 497 days.
*/

long
panos_time ()
{
	struct { unsigned int low,high ; }	now ;

	BinaryTime ( &now ) ;
	return ( (long)now.low ) ;
}

#endif	/* HOST */
