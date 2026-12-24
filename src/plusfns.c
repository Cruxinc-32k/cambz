/*
**	File:	plus_fns.c
**
**	(C)opyright 1987-1992 InfoTaskforce.
*/

#include	"infocom.h"

/*
**	PLUS Interpreter Function Definitions.
*/

Void
parameter_copy ( src,dst )
word	*src ;
word	*dst ;
{
	word	src_size ;
	word	dst_size ;

	src_size = *src++ ;
	dst_size = *dst++ ;
	if ( (int)(src_size) > (int)(dst_size) )
	{
		src += dst_size ;
		dst += dst_size ;
		src_size -= dst_size ;
		while ( src_size != 0 )	/* CambZ: not x--, see PORTING.md */
		{
			--src_size ;
			*dst++ = *src++ ;
		}
	}
}

Void
plus_compare2 ()
{
	extern word		param_stack[] ;

	register word	*ptr	= &param_stack[1] ;
	register word	data ;			/* Parameter 1 */
	register word	address ;		/* Parameter 2 */
	register word	num_words ;		/* Parameter 3 */
	word			addr_page ;
	word			addr_offset ;

	data = *ptr++ ;
	address = *ptr++ ;
	num_words = *ptr++ ;
	addr_page = address / BLOCK_SIZE ;
	addr_offset = address % BLOCK_SIZE ;
	while ( num_words != 0 )	/* CambZ: not x--, see PORTING.md */
	{
		--num_words ;
		if ( data == get_word ( &addr_page,&addr_offset ) )
		{
			address = ( addr_page * BLOCK_SIZE ) + addr_offset - 2 ;
			store ( address ) ;
			ret_value ( TRUE ) ;
			return ;
		}
	}
	store ( (word)0 ) ;
	ret_value ( FALSE ) ;
}

Void
adv_compare2 ()
{
	extern word		param_stack[] ;
	extern word		default_param_stack[] ;

	register word	*ptr	= &param_stack[1] ;
	register word	data ;			/* Parameter 1 */
	register word	address ;		/* Parameter 2 */
	register word	num_words ;		/* Parameter 3 */
	register word	inc ;			/* Parameter 4 */
	register word	data_size ;		/* Parameter 4 */
	word			addr_page ;
	word			addr_offset ;

	default_param_stack[0] = 4 ;
	default_param_stack[4] = 0x82 ;
	parameter_copy ( default_param_stack,param_stack ) ;
	data = *ptr++ ;
	address = *ptr++ ;
	num_words = *ptr++ ;
	inc = *ptr & 0x7F ;
	data_size = *ptr & 0x80 ;
	while ( num_words != 0 )	/* CambZ: not x--, see PORTING.md */
	{
		--num_words ;
		addr_page = address / BLOCK_SIZE ;
		addr_offset = address % BLOCK_SIZE ;
		if ( data_size != 0 )
		{
			if ( data == get_word ( &addr_page,&addr_offset ) )
			{
				store ( address ) ;
				ret_value ( TRUE ) ;
				return ;
			}
		}
		else
		{
			/*
			**	CambZ: the whole of data, not its low byte: a value over
			**	255 matches no byte (Standard 1.1, scan_table).
			*/

			if ( (int)(data) == (int)get_byte ( &addr_page,&addr_offset ) )
			{
				store ( address ) ;
				ret_value ( TRUE ) ;
				return ;
			}
		}
		address += inc ;
	}
	store ( (word)0 ) ;
	ret_value ( FALSE ) ;
}

Void
gosub2 ( address )
word	address ;
{
	extern proc_ptr	jmp_op2[] ;
	extern word		param_stack[] ;

	param_stack[0] = 1 ;
	param_stack[1] = address ;

	/*
	**	Call the current "gosub" opcode ...
	*/

	{								/* CambZ: not (*jmp_op2[n])(), see PORTING.md */

		proc_ptr	op = jmp_op2[0x20] ;

		(*op)() ;

	}
}

Void
erase_line ( mode )
word	mode ;
{
	/*
	**	"mode" must be 1.
	**	The characters at the cursor and to the right are erased.
	**	The cursor itself is not moved.
	*/

	if ( mode == 1 )
		ERASE_TO_EOLN () ;
}

Void
do_clear_screen ( param )
word	param ;
{
	extern header	data_head ;
	extern word		window_height ;
	extern int		screen_height ;
	extern word		top_screen_line ;

	signed_word		window ;
	int				x ;
	int				y ;

	extern word		current_window ;

	window = SIGNED_WORD(param) ;

	/*
	**	CambZ: the text waiting in the print buffer is printed first, as
	**	it was before the window was erased, and the buffer emptied. A
	**	single key read ("get_key ()") shows the buffer without emptying
	**	it, so that it is printed again in the same place; a window
	**	erased in between had it printed after, on the cleared screen:
	**	Christminster's "[press a key to begin]" stayed there.
	**
	**	As the Standard has it (1.0, 8.7.3.2), in version 5 the cursor goes
	**	to the top left-hand corner of the window erased, if it is the
	**	window in use, and -2 clears the screen without joining the
	**	windows. ITF had no -2, and put the cursor back where it was.
	*/

	flush_prt_buff ( TRUE ) ;
	x = GET_X () ;
	y = GET_Y () ;
	switch ( window )
	{
		case -1:
				split_screen ( (word)0 ) ;
				ERASE_WINDOW ( top_screen_line,(word)(screen_height & 0xFFFF) ) ;
				if ( data_head.z_code_version == VERSION_4 )
				{
					/*
					**	cursor to bottom l.h.s
					*/

					GOTO_XY ( 0,screen_height - 1 ) ;
					return ;
				}
				x = 0 ;
				y = (int)top_screen_line ;
				break ;
		case -2:
				ERASE_WINDOW ( top_screen_line,(word)(screen_height & 0xFFFF) ) ;
				if ( data_head.z_code_version >= VERSION_5 )
				{
					x = 0 ;
					y = (int)top_screen_line ;
					if ( (int)(current_window) == 0 )
						y += (int)window_height ;
				}
				break ;
		case 0:
				ERASE_WINDOW ( window_height,(word)(screen_height & 0xFFFF) ) ;
				if (( data_head.z_code_version >= VERSION_5 )
					&& ( (int)(current_window) == 0 ))
				{
					x = 0 ;
					y = (int)window_height ;
				}
				break ;
		case 1:
				ERASE_WINDOW ( top_screen_line,window_height ) ;
				if (( data_head.z_code_version >= VERSION_5 )
					&& ( (int)(current_window) == 1 ))
				{
					x = 0 ;
					y = (int)top_screen_line ;
				}
				break ;
	}
	GOTO_XY ( x,y ) ;
}

Void
set_cursor_posn ()
{
	/*
	**	Here is some code from either a MAC or an AMIGA.
	**	It is different to that used by the IBM PC (see below).
	**	Which is better ?
	**
	**		if ( current_window != 1 )
	**			error ( PLUS_ERROR_2 ) ;
	**		GOTO_XY ( param_stack[2],param_stack[1] ) ;
	*/

	extern header	data_head ;
	extern word		param_stack[] ;
	extern word		current_window ;
	extern boolean	use_buffered_io ;

	if ( data_head.z_code_version >= VERSION_5 )
	{
		/*
		**	CambZ: in version 5 the cursor is moved only in the upper
		**	window; the opcode has no effect when the lower window is
		**	selected (Standard 1.0, 8.7.2.3), as Frotz, Bocfel, ifvms.js
		**	and fizmo have it. ITF moved it, and on Panos, where the line
		**	decides the window, Theatre's "set_cursor 1 20" in the lower
		**	window put the lower window's text in the one-line upper
		**	window, where each line scrolled away as it was written.
		*/

		flush_prt_buff ( TRUE ) ;
		if (( data_head.z_code_version > VERSION_5 ) || ( current_window != 0 ))
			GOTO_XY ( (int)(--param_stack[2]),(int)(--param_stack[1]) ) ;
	}
	else
	{
		if ( use_buffered_io == FALSE )
		{
			if ( current_window != 0 )
				GOTO_XY ( (int)(--param_stack[2]),(int)(--param_stack[1]) ) ;
		}
	}
}

Void
set_text_mode ( mode )
word	mode ;
{
	/*
	**	Mode:
	**			0 = NORMAL_MODE ;
	**			1 = INVERSE_MODE ;
	**			2 = BOLD_MODE ;
	*/

	/*
	**	In interpreters prior to VERSION_5, the "mode" parameter is not
	**	checked before being incremented and passed to "print_char ()".
	**	In VERSION_5 and subsequent interpreters, the "mode" parameter
	**	is checked first.
	**
	**	However, there is no reason for us not to adopt the VERSION_5
	**	method for all versions of the interpreter.
	**
	**	Interpreters prior to VERSION_5 did not include the statement:
	**
	**				if ( mode < 5 )
	*/

	if ( (int)(mode) < 5 )
		print_char ( ++mode ) ;
}

Void
io_buffer_mode ( param )
word	param ;
{
	extern boolean	use_buffered_io ;

	if ( param == 0 )
	{
		use_buffered_io = FALSE ;
		flush_prt_buff ( FALSE ) ;
	}
	else
		use_buffered_io = TRUE ;
}

/*
**	The streams to memory open under the one in use: their tables, where
**	the next character goes in each and how many each has.
*/

#define		STREAM_DEPTH	15

static byte_ptr		stream_buffer[STREAM_DEPTH] ;
static byte_ptr		stream_ptr[STREAM_DEPTH] ;
static word			stream_length[STREAM_DEPTH] ;
static int			stream_depth = 0 ;

Void
io_mode ()
{
	extern header		data_head ;
	extern word			param_stack[] ;
	extern byte_ptr		base_ptr ;
	extern byte_ptr		internal_io_buffer ;
	extern byte_ptr		internal_io_ptr ;
	extern word			int_io_buff_length ;
	extern boolean		enable_screen ;
	extern boolean		script_on ;
	extern boolean		use_internal_buffer ;

	byte_ptr			ptr ;
	signed_word			mode ;

	mode = SIGNED_WORD(param_stack[1]) ;
	switch ( mode )
	{
		case 1:
				enable_screen = TRUE ;
				break ;
		case 2:
				if ( script_on == FALSE )
				{
					data_head.script_status |= SCRIPT_MODE_ON ;
					if (( script_on = open_script () ) == FALSE )
						data_head.script_status = SCRIPT_ERROR ;
					ptr = (byte_ptr) &(((header_ptr)base_ptr) -> script_status) ;
					*ptr++ = MOST_SIGNIFICANT_BYTE ( data_head.script_status ) ;
					*ptr = LEAST_SIGNIFICANT_BYTE ( data_head.script_status ) ;
				}
				break ;
		case 3:
				/*
				**	CambZ: a stream opened while one is open is kept
				**	until it is closed, up to STREAM_DEPTH deep
				**	(Standard 1.0, 7.1.2.1).
				*/

				if ( use_internal_buffer == TRUE )
				{
					if ( stream_depth >= STREAM_DEPTH )
						break ;
					stream_buffer[stream_depth] = internal_io_buffer ;
					stream_ptr[stream_depth] = internal_io_ptr ;
					stream_length[stream_depth] = int_io_buff_length ;
					++stream_depth ;
				}
				use_internal_buffer = TRUE ;
				internal_io_buffer = base_ptr + param_stack[2] ;
				int_io_buff_length = 0 ;
				internal_io_ptr = internal_io_buffer + 2 ;
				break ;
		case -1:
				enable_screen = FALSE ;
				break ;
		case -2:
				script_on = FALSE ;
				data_head.script_status &= SCRIPT_MODE_OFF ;
				close_script () ;
				ptr = (byte_ptr) &(((header_ptr)base_ptr) -> script_status) ;
				*ptr++ = MOST_SIGNIFICANT_BYTE ( data_head.script_status ) ;
				*ptr = LEAST_SIGNIFICANT_BYTE ( data_head.script_status ) ;
				break ;
		case -3:
				/*
				**	CambZ: the length is written before the text, and
				**	nothing after it (ITF wrote a 0, over whatever the
				**	game had there).
				*/

				if ( use_internal_buffer == FALSE )
					break ;
				*internal_io_buffer++ = MOST_SIGNIFICANT_BYTE ( int_io_buff_length ) ;
				*internal_io_buffer = LEAST_SIGNIFICANT_BYTE ( int_io_buff_length ) ;
				if ( stream_depth > 0 )
				{
					--stream_depth ;
					internal_io_buffer = stream_buffer[stream_depth] ;
					internal_io_ptr = stream_ptr[stream_depth] ;
					int_io_buff_length = stream_length[stream_depth] ;
				}
				else
					use_internal_buffer = FALSE ;
				break ;
	}
}

Void
get_key ()
{
	extern header	data_head ;
	extern word		param_stack[] ;
	extern int		linecount ;

	int				x ;
	int				y ;

	if ( data_head.z_code_version >= VERSION_5 )
	{
		x = GET_X () ;
		y = GET_Y () ;
		print_buffer () ;
		GOTO_XY ( x,y ) ;
	}

	linecount = 0 ;
	if ( param_stack[1] == 1 )
	{
		/*
		**	CambZ: a time of 0 is no time limit, and the time is passed
		**	on in tenths of a second, the unit of "ONE_SECOND". Divided
		**	by 10, a time under a second was 0, which "wait_for_key ()"
		**	took for 65536.
		*/

		if ( ( (int)(param_stack[0]) < 3 ) || ( param_stack[2] == 0 ) )
		{
			store ( read_the_key () ) ;
			return ;
		}
		else
		{
			if ( wait_for_key ( param_stack[2],param_stack[3] ) == TRUE )
			{
				store ( read_the_key () ) ;
				return ;
			}
		}
	}
	store ( (word)0 ) ;
}

word
read_the_key ()
{
	/*
	**	This routine assumes that special keys such as the cursor
	**	movement and backspace/delete keys have been translated by
	**	the "GET_CH" routine.
	**
	**	The following translations are suggested:
	**
	**		DELETE		-> BACK_SPACE character ('\b')
	**		LEFT_ARROW	-> BACK_SPACE character ('\b')
	**		RIGHT_ARROW	-> BELL character (0x07)
	**		UP_ARROW	-> VERTICAL_TAB character (0x0B)
	**		DOWN_ARROW	-> CARRIAGE_RETURN character ('\r')
	**
	**	This routine translates '\n' to '\r'.
	*/

	register int	ch ;
	register int	done	= FALSE ;

	while ( ! done )
	{
		switch ( ch = cz_input_char ( TRUE ) )
		{
			case EOF:
						quit () ;
						ch = '\r' ;
						done = TRUE ;
						break ;
			case BELL:
			case VERTICAL_TAB:
			case '\b':
			case '\r':
						done = TRUE ;
						break ;
			case '\n':
						ch = '\r' ;
						done = TRUE ;
						break ;
			default:
						if ( ch >= ' ' )
							done = TRUE ;
						break ;
		}
	}
	return ( (word)(ch & 0xFFFF) ) ;
}

boolean
wait_for_key ( time_out,address )
word	time_out ;
word	address ;
{
	extern FILE		*batch_input ;

	register word	delay ;
	register long	now ;
	register long	next ;
	int				ch ;

	/*
	**	CambZ: in batch mode a "`" in the commands is a key not pressed:
	**	the time runs out there at once, and the routine is called. Any
	**	other character is a key pressed in time.
	*/

	if ( batch_input != (FILE *)0 )
	{
		for ( ;; )
		{
			if (( ch = getc ( batch_input )) != '`' )
			{
				if ( ch != EOF )
					ungetc ( ch,batch_input ) ;
				return ( TRUE ) ;
			}
			if ( special_gosub ( address ) != 0 )
				return ( FALSE ) ;
		}
	}

	do
	{
		delay = time_out ;
		do
		{
			now = TIME_FUNCTION ;
			do
			{
				if ( KBD_HIT () )
					return ( TRUE ) ;
				next = TIME_FUNCTION ;
			} while ( next - now < ONE_SECOND ) ;
			now = next ;
		} while ( --delay != 0 ) ;
	} while ( special_gosub ( address ) == 0 ) ;
	return ( FALSE ) ;
}

word
special_gosub ( address )
word	address ;
{
	extern proc_ptr	jmp_op2[] ;
	extern word		param_stack[] ;
	extern word		pc_page ;
	extern word		*stack ;
	extern boolean	stop ;

	word			value ;
	boolean			old_stop ;

	old_stop = stop ;
	*(--stack) = pc_page ;
	pc_page = EMPTY_PAGE ;
	param_stack[0] = 1 ;
	param_stack[1] = address ;

	/*
	**	Call the current "gosub" opcode ...
	*/

	{								/* CambZ: not (*jmp_op2[n])(), see PORTING.md */

		proc_ptr	op = jmp_op2[0x20] ;

		(*op)() ;

	}

	execute_opcode () ;
	value = *stack++ ;
	pc_page = *stack++ ;
	fix_pc () ;
	stop = old_stop ;
	return ( value ) ;
}

/*
**	ADVANCED Interpreter Function Definitions.
*/

Void
gosub4 ()
{
	call ( PROCEDURE ) ;
}

Void
gosub5 ( address )
word	address ;
{
	extern word		param_stack[] ;

	param_stack[0] = 1 ;
	param_stack[1] = address ;
	gosub4 () ;
}

Void
call ( type )
word	type ;
{
	extern word		pc_offset ;
	extern word		pc_page ;
	extern word		*stack_base ;
	extern word		*stack_var_ptr ;
	extern word		*stack ;
	extern word		param_stack[] ;
	extern byte		local_params ;

	register word	*param_ptr = &param_stack[0] ;
	register word	address ;
	register int	num_params ;
	int				vars ;

	num_params = (int) *param_ptr++ ;
	if (( address = *param_ptr++ ) == 0 )
	{
		if ( type != PROCEDURE )
			store ( address ) ;
	}
	else
	{
		--num_params ;
		*(--stack) = pc_page ;
		*(--stack) = pc_offset ;
		*(--stack) = type | local_params ;

		/*
		**	Push offset of old stack_var_ptr from stack_base onto stack
		*/

		*(--stack) = (word)((stack_var_ptr - stack_base) & 0xFFFF) ;

		pc_page = PLUS_PAGE ( address ) ;
		pc_offset = PLUS_OFFSET ( address ) ;
		fix_pc () ;

		/*
		**	The value of the current stack pointer is the
		**	new value of stack_var_ptr.
		*/

		stack_var_ptr = stack ;
		local_params = num_params ;

		/*
		**	Global variables 1 to 15 are Local variables, which
		**	reside on the stack (and so are local to each procedure).
		*/

		vars = (int) next_byte () ;
		if ( vars > ( (int)LOCAL_VARS - 1 ) )
		{
			display ( "Bad loc num" ) ;
			vars = LOCAL_VARS - 1 ;
		}
		/*
		**	CambZ: arguments beyond the routine's local variables are
		**	dropped, without a word (Standard 1.0, 6.4.4.1). ITF printed
		**	"Bad optional num", which Inform's library gives cause for
		**	(Curses, listing objects).
		*/

		if ( num_params > vars )
			num_params = vars ;
		vars -= num_params ;
		while ( num_params-- )
			*(--stack) = *param_ptr++ ;
		while ( vars-- )
			*(--stack) = 0 ;
	}
}

Void
branch_true ()
{
	ret_value ( TRUE ) ;
}

Void
throw_away_stack_frame ( value,stack_offset )
word	value ;
word	stack_offset ;
{
	extern word		*stack_base ;
	extern word		*stack_var_ptr ;

	register word	*new_svp ;

	new_svp = stack_base + SIGNED_WORD(stack_offset) ;
	if ( new_svp < stack_var_ptr )
		display ( "Bad Throw" ) ;
	else
	{
		stack_var_ptr = new_svp ;
		adv_rtn ( value ) ;
	}
}

Void
parse ()
{
	extern word			default_param_stack[] ;
	extern word			param_stack[] ;
	extern byte_ptr		base_ptr ;
	extern byte_ptr		main_vocab_list ;

	byte_ptr			in_buf_strt ;
	byte_ptr			word_buff_strt ;
	byte_ptr			vocab_strt ;

	default_param_stack[0] = 4 ;
	default_param_stack[3] = 0 ;
	default_param_stack[4] = 0 ;
	parameter_copy ( default_param_stack,param_stack ) ;

	in_buf_strt = base_ptr + param_stack[1] ;
	word_buff_strt = base_ptr + param_stack[2] ;
	if ( param_stack[3] == 0 )
		vocab_strt = main_vocab_list ;
	else
		vocab_strt = base_ptr + param_stack[3] ;
	advanced_parse_buffer ( in_buf_strt,word_buff_strt,vocab_strt,param_stack[4] ) ;
}

Void
encrypt ( param1,param2,param3,param4 )
word	param1 ;
word	param2 ;
word	param3 ;
word	param4 ;
{
	extern byte_ptr		base_ptr ;

	word				coded[PLUS_ENCODED_SIZE_N] ;
	byte_ptr			ptr ;
	register word		i ;

	ptr = base_ptr + param1 + param3 ;
	i = get_code ( &ptr,PLUS_CHARS_PER_WORD,coded ) ;
	ptr = base_ptr + param4 ;
	for ( i = 0 ; (int)(i) < PLUS_ENCODED_SIZE ; i++ )
	{
		*ptr++ = MOST_SIGNIFICANT_BYTE ( coded[i] ) ;
		*ptr++ = LEAST_SIGNIFICANT_BYTE ( coded[i] ) ;
	}
}

Void
block_copy ()
{
	extern word				param_stack[] ;
	extern byte_ptr			base_ptr ;

	register word			*ptr		= &param_stack[1] ;
	register boolean		negative	= FALSE ;
	register byte_ptr		dst ;
	register word			src_offset ;	/* Parameter 1 */
	register word			dst_offset ;	/* Parameter 2 */
	register signed_word	num_words ;		/* Parameter 3 */
	word					addr_page ;
	word					addr_offset ;

	src_offset = *ptr++ ;
	dst_offset = *ptr++ ;
	if ( src_offset != dst_offset )
	{
		num_words = SIGNED_WORD(*ptr) ;
		if ( num_words != 0 )
		{
			if ( num_words < 0 )
			{
				negative = TRUE ;
				num_words = -num_words ;
			}
			if ( dst_offset == 0 )
			{
				dst = base_ptr + src_offset ;
				while ( num_words-- )
					*dst++ = 0 ;
			}
			else
			{
				if	(
						( negative )
						||
						( (int)(src_offset) > (int)(dst_offset) )
						||
						( (int)((word)(( SIGNED_WORD(src_offset) + num_words ) & 0xFFFF)) < (int)(dst_offset) )
					)
				{
					dst = base_ptr + dst_offset ;
					addr_page = src_offset / BLOCK_SIZE ;
					addr_offset = src_offset % BLOCK_SIZE ;
					while ( num_words-- )
						*dst++ = get_byte ( &addr_page,&addr_offset ) ;
				}
				else
				{
					dst = base_ptr + ( dst_offset + num_words ) ;
					src_offset += num_words ;
					while ( num_words-- )
					{
						--src_offset ;
						addr_page = src_offset / BLOCK_SIZE ;
						addr_offset = src_offset % BLOCK_SIZE ;
						*(--dst) = get_byte ( &addr_page,&addr_offset ) ;
					}
				}
			}
		}
	}
}

Void
print_text ()
{
	extern word		default_param_stack[] ;
	extern word		param_stack[] ;

	register word	*ptr	= &param_stack[1] ;
	register word	address ;		/* Parameter 1 */
	register word	line_width ;	/* Parameter 2 */
	register word	num_lines ;		/* Parameter 3 */
	register word	count ;
	word			addr_page ;
	word			addr_offset ;
	int				cursor_x ;
	int				cursor_y ;

	default_param_stack[0] = 3 ;
	default_param_stack[3] = 1 ;
	parameter_copy ( default_param_stack,param_stack ) ;

	cursor_x = GET_X () ;
	cursor_y = GET_Y () ;
	address = *ptr++ ;
	line_width = *ptr++ ;
	num_lines = *ptr++ ;
	if ( (int)(line_width) > 0 )
	{
		while ( num_lines )
		{
			count = line_width ;
			addr_page = address / BLOCK_SIZE ;
			addr_offset = address % BLOCK_SIZE ;
			while ( count != 0 )	/* CambZ: not x--, see PORTING.md */
			{
				--count ;
				print_char ( (word) get_byte ( &addr_page,&addr_offset ) ) ;
			}
			if ( --num_lines )
			{
				/*
				**	New Line.
				*/

				GOTO_XY ( cursor_x,++cursor_y ) ;
				address += line_width ;
			}
		}
	}
}

Void
num_local_params ( num_params )
word	num_params ;
{
	extern byte		local_params ;

	if ( (int)(num_params) <= (int)((word)local_params) )
		ret_value ( TRUE ) ;
	else
		ret_value ( FALSE ) ;
}

Void
logical_shift ( param1,param2 )
word	param1 ;
word	param2 ;
{
	register signed_word	bits_to_shift ;

	bits_to_shift = SIGNED_WORD(param2) ;
	if ( bits_to_shift < 0 )
		store ( (word)(( param1 >> ( -bits_to_shift ) ) & 0xFFFF) ) ;
	else
		store ( (word)(( param1 << bits_to_shift ) & 0xFFFF) ) ;
}

Void
arithmetic_shift ( param1,param2 )
word	param1 ;
word	param2 ;
{
	register signed_word	bits_to_shift ;

	bits_to_shift = SIGNED_WORD(param2) ;
	if ( bits_to_shift < 0 )
	{
		if ( ( SIGNED_WORD(param1) ) < 0 )
			store ( (word)(( ~(SIGNED_WORD( ~param1 ) >> ( -bits_to_shift )) ) & 0xFFFF) ) ;
		else
			store ( (word)(( SIGNED_WORD(param1) >> ( -bits_to_shift ) ) & 0xFFFF) ) ;
	}
	else
		store ( (word)(( param1 << bits_to_shift ) & 0xFFFF) ) ;
}

Void
set_current_font ( new_font )
word	new_font ;
{
	extern word		current_font ;

	word			last_font ;

	/*
	**	When the "new_font" parameter equals 1, the normal font is selected.
	**	When the "new_font" parameter equals 3, the graphics font is selected.
	**
	**	These are currently the only valid parameters - used in "Beyond Zork".
	*/

	/*
	**	CambZ: as the Standard has it (1.0, 8.1.3), a font the interpreter
	**	has not is refused, with 0, and the font is not changed: CambZ has
	**	the normal font, 1, which is of fixed pitch, as font 4 is, and not
	**	font 3, the character graphics, which games then do without, as
	**	SameGame draws its box. Font 0 asks for the font, changing nothing
	**	(Standard 1.1). ITF took every font, and SameGame drew its box in
	**	letters.
	*/

	last_font = current_font ;
	if ( (int)(new_font) == 0 )
	{
		store ( last_font ) ;
		return ;
	}
	if (( (int)(new_font) != 1 ) && ( (int)(new_font) != 4 ))
	{
		store ( (word)0 ) ;
		return ;
	}
	if ( (int)(new_font) != (int)(last_font) )
	{
		current_font = new_font ;
		SET_FONT ( new_font ) ;
	}
	store ( last_font ) ;
}

Void
clear_flag ()
{
	/*
	**	Load a register with 0 but don't do anything with it.
	*/
}

Void
set_flag ()
{
	/*
	**	Load a register with 1 but don't do anything with it.
	*/
}

int
array_test ( ptr,value )
byte_ptr	ptr ;
word		value ;
{
	/*
	**	This function is only used by "test_byte_array ()".
	**	On a MAC, it always returns -1.
	*/

	return ( -1 ) ;
}

Void
test_byte_array ( value,offset )
word	value ;
word	offset ;
{
	extern byte_ptr		base_ptr ;

	register byte_ptr	ptr ;

	ptr = base_ptr + offset ;
	if ( array_test ( ptr,value ) >= 0 )
		ret_value ( TRUE ) ;
	else
		ret_value ( FALSE ) ;
}

/*
**	Save/Restore Game Context (@save_undo and @restore_undo).
**
**	CambZ: up to UNDO_LEVELS contexts are kept, most recent last, in a
**	ring: "undo_first" is the oldest, and "undo_count" how many there
**	are. Each is the dynamic memory, the stack, the program counter and
**	the number of arguments the routine was given ("local_params", which
**	ITF did not keep, so that after an undo check_arg_count saw the
**	routine that undid). The first context's memory is "saved_context",
**	which "allocate" makes with the game's; the others are made when
**	first needed, and if one cannot be, the oldest is used again.
*/

#define		UNDO_LEVELS		8

static byte_ptr		undo_memory[UNDO_LEVELS] ;
static word			*undo_stack_space[UNDO_LEVELS] ;
static word			*undo_stack_var_ptr[UNDO_LEVELS] ;
static word			*undo_stack[UNDO_LEVELS] ;
static word			undo_pc_page[UNDO_LEVELS] ;
static word			undo_pc_offset[UNDO_LEVELS] ;
static byte			undo_local_params[UNDO_LEVELS] ;
static int			undo_first = 0 ;
static int			undo_count = 0 ;

/*
**	Make context "n" if it is not made. FALSE if it cannot be.
*/

static boolean
undo_make ( n )
int		n ;
{
	extern header		data_head ;

	if ( undo_memory[n] == (byte_ptr)0 )
	{
		undo_memory[n] = (byte_ptr) MALLOC ( (long)data_head.save_bytes ) ;
		if ( undo_memory[n] == (byte_ptr)0 )
			return ( FALSE ) ;
	}
	if ( undo_stack_space[n] == (word *)0 )
	{
		undo_stack_space[n] = (word *) MALLOC ( (long)STACK_SIZE_N * (long)sizeof ( word )) ;
		if ( undo_stack_space[n] == (word *)0 )
			return ( FALSE ) ;
	}
	return ( TRUE ) ;
}

Void
save_context ()
{
	extern header		data_head ;
	extern byte_ptr		base_ptr ;
	extern byte_ptr		saved_context ;
	extern word			stack_space[] ;
	extern word			*stack_var_ptr ;
	extern word			*stack ;
	extern word			pc_page ;
	extern word			pc_offset ;
	extern byte			local_params ;

	byte_ptr			p ;
	byte_ptr			q ;
	int					i ;
	int					n ;

	/*
	**	Stored Values:
	**
	**		-1 == 0xFFFF	: Context Save/Restore feature not implemented.
	**		0				: Context Save/Restore Error.
	**		1				: Context Save Successful.
	**		2				: Context Restore Successful.
	*/

	if ( saved_context == (byte_ptr)0 )
	{
		store ( (word)0 ) ;
		return ;
	}
	if ( undo_memory[0] == (byte_ptr)0 )
		undo_memory[0] = saved_context ;		/* first, made with the game */
	if ( undo_count == UNDO_LEVELS )
	{
		undo_first = ( undo_first + 1 ) % UNDO_LEVELS ;
		--undo_count ;
	}
	n = ( undo_first + undo_count ) % UNDO_LEVELS ;
	while ( ! undo_make ( n ) )
	{
		/*
		**	No memory for another: give this one the oldest's, and
		**	the oldest whatever this one had, and forget the oldest.
		**	"n" stays the next after the newest.
		*/

		byte_ptr	memory ;
		word		*stack_copy ;
		int			oldest ;

		if ( undo_count == 0 )
		{
			store ( (word)0 ) ;
			return ;
		}
		oldest = undo_first ;
		memory = undo_memory[n] ;
		undo_memory[n] = undo_memory[oldest] ;
		undo_memory[oldest] = memory ;
		stack_copy = undo_stack_space[n] ;
		undo_stack_space[n] = undo_stack_space[oldest] ;
		undo_stack_space[oldest] = stack_copy ;
		undo_first = ( undo_first + 1 ) % UNDO_LEVELS ;
		--undo_count ;
	}
	p = base_ptr ;
	q = undo_memory[n] ;
	for ( i = 0 ; i < (int)(data_head.save_bytes) ; i++ )
		*q++ = *p++ ;
	for ( i = 0 ; i < STACK_SIZE_N ; i++ )
		undo_stack_space[n][i] = stack_space[i] ;
	undo_stack_var_ptr[n] = stack_var_ptr ;
	undo_stack[n] = stack ;
	undo_pc_page[n] = pc_page ;
	undo_pc_offset[n] = pc_offset ;
	undo_local_params[n] = local_params ;
	++undo_count ;
	store ( (word)1 ) ;
}

Void
restore_context ()
{
	extern header		data_head ;
	extern byte_ptr		base_ptr ;
	extern byte_ptr		saved_context ;
	extern word			stack_space[] ;
	extern word			*stack_var_ptr ;
	extern word			*stack ;
	extern word			pc_page ;
	extern word			pc_offset ;
	extern byte			local_params ;

	byte_ptr			p ;
	byte_ptr			q ;
	int					i ;
	int					n ;

	/*
	**	Stored Values:
	**
	**		-1 == 0xFFFF	: Context Save/Restore feature not implemented.
	**		0				: Context Save/Restore Error.
	**		1				: Context Save Successful.
	**		2				: Context Restore Successful.
	*/

	if ( saved_context == (byte_ptr)0 )
	{
		store ( (word)0xFFFF ) ;
		return ;
	}
	if ( undo_count == 0 )
	{
		store ( (word)0 ) ;
		return ;
	}
	--undo_count ;
	n = ( undo_first + undo_count ) % UNDO_LEVELS ;
	p = undo_memory[n] ;
	q = base_ptr ;
	for ( i = 0 ; i < (int)(data_head.save_bytes) ; i++ )
		*q++ = *p++ ;
	for ( i = 0 ; i < STACK_SIZE_N ; i++ )
		stack_space[i] = undo_stack_space[n][i] ;
	stack_var_ptr = undo_stack_var_ptr[n] ;
	stack = undo_stack[n] ;
	pc_page = undo_pc_page[n] ;
	pc_offset = undo_pc_offset[n] ;
	local_params = undo_local_params[n] ;
	fix_pc () ;
	store ( (word)2 ) ;
}

/*
**	CambZ: "print_unicode" and "check_unicode", extended opcodes 11 and 12
**	(Standard 1.0, 3.8.5), which ITF had not. CambZ has the printable ASCII
**	characters only: "check_unicode" says those can be printed and typed
**	(3), and no others (0); "print_unicode" prints them, and "?" for any
**	other character.
*/

Void
print_unicode ( ch )
word	ch ;
{
	if (( (int)(ch) >= 32 ) && ( (int)(ch) <= 126 ))
		print_char ( ch ) ;
	else
		print_char ( (word)'?' ) ;
}

Void
check_unicode ( ch )
word	ch ;
{
	if (( (int)(ch) >= 32 ) && ( (int)(ch) <= 126 ))
		store ( (word)3 ) ;
	else
		store ( (word)0 ) ;
}
