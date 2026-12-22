/*
**	File:	file.c
**
**	(C)opyright 1987-1992 InfoTaskforce.
*/

#include	"infocom.h"

#define		NAME_SIZE	80

char	name[NAME_SIZE + 1] ;
FILE	*game_file	= (FILE *)0 ;

/*
**	CambZ: on Panos the story is loaded whole with Panos's "LoadFile", one
**	OSFILE on the host, and read from memory. Run from a command file,
**	Panos's "fopen" of a file fails (and may leave Panos to panic as it
**	tidies up), and "fread" reads a file at 0.9 ms a byte (PORTING.md).
**	"story_seek" and "story_read" stand for "fseek" and "fread" of the
**	story.
*/

#ifndef	HOST

extern int		GetFileInformation () PANOS_ASM ;
extern int		LoadFile () PANOS_ASM ;

struct panos_file_data
{
	unsigned int	load_address ;
	unsigned int	exec_address ;
	unsigned int	length ;
	unsigned int	attributes ;
} ;

struct panos_binary_time
{
	unsigned int	low ;
	unsigned int	high ;
} ;

static char		*story_bytes	= (char *)0 ;
static long		story_length	= 0L ;
static long		story_at		= 0L ;

#endif	/* HOST */

static int
story_seek ( offset )
long	offset ;
{
#ifdef	HOST
	return ( fseek ( game_file,offset,0 ) ) ;
#else
	if (( offset < 0L ) || ( offset > story_length ))
		return ( -1 ) ;
	story_at = offset ;
	return ( 0 ) ;
#endif	/* HOST */
}

static int
story_read ( ptr,size,count )
char	*ptr ;
int		size ;
int		count ;
{
#ifdef	HOST
	return ( fread ( ptr,size,count,game_file ) ) ;
#else
	register char	*from ;
	register long	length ;
	long			items ;

	length = (long)size * (long)count ;
	if ( length > story_length - story_at )
		length = story_length - story_at ;
	items = length / (long)size ;
	from = story_bytes + story_at ;
	story_at += length ;
	while ( length > 0L )
	{
		*ptr++ = *from++ ;
		--length ;
	}
	return ( (int)items ) ;
#endif	/* HOST */
}

Void
read_header ( head )
header	*head ;
{
	/*
	**	Read the Data File Header.
	**
	**	This routine does not read the data-file header
	**	directly into a header structure because certain
	**	machines like the VAX 11/780 store integers in
	**	a different way to machines based on processors
	**	like the 68000 ( a 68000 stores the high byte
	**	first, while a VAX stores the low byte first ).
	**	Consequently, if the header is read directly
	**	into a structure, the integer values are
	**	interpreted differently by the two machines.
	**
	**	Note:
	**		The parameter "head" is of type "header *"
	**		NOT "header_ptr" - these definitions are
	**		different for MSDOS Compilers ("header_ptr" is huge).
	*/

	header	buffer ;

	if ( story_seek ( 0L ) < 0 )
	{
		display ( "Failed to Seek Start of File\n" ) ;
		quit () ;
	}
	else
	{
		if ( story_read ((char *)(&buffer),sizeof(header),1 ) != 1 )
		{
			display ( "Failed to read File Header\n" ) ;
			quit () ;
		}
		else
		{
			assign ( head,(byte_ptr)&buffer ) ;
			if	(
					( head -> z_code_version == 0 )
					||
					( head -> z_code_version > MAX_VERSION )
				)
			{
				error ( ERR_HEADER ) ;
			}
		}
	}
}

Void
assign ( head,buffer )
header		*head ;
byte_ptr	buffer ;
{
	/*
	**	Process the raw header data in "buffer" and put
	**	it into the appropriate fields in "head". This
	**	processing is required because of the way different
	**	machines internally represent 'words'.
	**
	**	Note:
	**		The parameter "head" is of type "header *"
	**		NOT "header_ptr" - these definitions are
	**		different for MSDOS Compilers ("header_ptr" is huge).
	*/

	int			i ;

	head -> z_code_version		= *buffer++ ;
	head -> mode_bits			= *buffer++ ;
	head -> release				= make_word ( &buffer ) ;
	head -> resident_bytes		= make_word ( &buffer ) ;
	head -> start				= make_word ( &buffer ) ;
	head -> vocab				= make_word ( &buffer ) ;
	head -> object_list			= make_word ( &buffer ) ;
	head -> globals				= make_word ( &buffer ) ;
	head -> save_bytes			= make_word ( &buffer ) ;
	head -> script_status		= make_word ( &buffer ) ;
	for ( i = 0 ; i < 6 ; i++ )
		head -> serial_no[i] = *buffer++ ;
	head -> common_word			= make_word ( &buffer ) ;
	head -> verify_length		= make_word ( &buffer ) ;
	head -> verify_checksum		= make_word ( &buffer ) ;
	head -> interpreter_number	= *buffer++ ;
	head -> interpreter_version	= *buffer++ ;
	head -> screen_height		= *buffer++ ;
	head -> screen_width		= *buffer++ ;
	head -> left				= *buffer++ ;
	head -> right				= *buffer++ ;
	head -> top					= *buffer++ ;
	head -> bottom				= *buffer++ ;
	head -> unknown1			= *buffer++ ;
	head -> unknown2			= *buffer++ ;
	for ( i = 0 ; i < 2 ; i++ )
		head -> padding1[i] = make_word ( &buffer ) ;
	head -> unknown3			= *buffer++ ;
	head -> unknown4			= *buffer++ ;
	head -> unknown5			= make_word ( &buffer ) ;
	for ( i = 0 ; i < 3 ; i++ )
		head -> padding2[i] = make_word ( &buffer ) ;
	head -> unknown6			= make_word ( &buffer ) ;
	for ( i = 0 ; i < 4 ; i++ )
		head -> padding3[i] = make_word ( &buffer ) ;
}

word
make_word ( ptr )
byte_ptr	*ptr ;
{
	/*
	**	Form a word from two bytes.
	**	(High byte before Low byte)
	*/

	word	value ;

	value = *(*ptr)++ ;
	value = ( value << 8 ) + *(*ptr)++ ;
	return ( value ) ;
}

int
open_file ( filename )
char	*filename ;
{
#ifdef	HOST

	/*
	**	Open a File for Reading
	*/

	if (( game_file = fopen ( filename,READ_STRING )) == (FILE *)0 )
		return ( FALSE ) ;
	return ( TRUE ) ;

#else

	struct panos_file_data		information ;
	struct panos_binary_time	date ;

	/*
	**	CambZ: load it all. Panos's STRING is the characters and their
	**	number; a negative result is an error.
	*/

	if ( GetFileInformation ( &information,&date,filename,strlen ( filename )) < 0 )
		return ( FALSE ) ;
	story_length = (long)information.length ;
	if (( story_bytes = (char *)MALLOC ( story_length )) == (char *)0 )
		return ( FALSE ) ;
	if ( LoadFile ( filename,strlen ( filename ),information.length,story_bytes ) < 0 )
	{
		FREE ( story_bytes ) ;
		story_bytes = (char *)0 ;
		return ( FALSE ) ;
	}
	story_at = 0L ;
	return ( TRUE ) ;

#endif	/* HOST */
}

Void
close_file ()
{
	/*
	**	Close an Open File
	*/

	if ( game_file != (FILE *)0 )
	{
		if ( fclose ( game_file ) )
			display ( "Cannot Close Game File\n" ) ;
		game_file = (FILE *)0 ;
	}
#ifndef	HOST
	if ( story_bytes != (char *)0 )
	{
		FREE ( story_bytes ) ;
		story_bytes = (char *)0 ;
	}
#endif	/* HOST */
}

Void
load_page ( block,num_blocks,ptr )
word		block ;
word		num_blocks ;
byte_ptr	ptr ;
{
	long	offset ;

	/*
	**	Read "num_block" blocks from Game File,
	**	starting with block "block", at the
	**	location pointed to by "ptr".
	*/

	offset = (long) block * BLOCK_SIZE ;
	if ( story_seek ( offset ) < 0 )
	{
		display ( "Failed to Seek required Blocks\n" ) ;
		quit () ;
	}
	else
	{
		if ( story_read ((char *)ptr,BLOCK_SIZE,(int)num_blocks ) < 0 )
		{
				display ( "Failed to Read required Blocks\n" ) ;
				quit () ;
		}
	}
}

boolean
filename ( prompt )
char	*prompt ;
{
	byte	ch ;
	int		i ;

	display ( prompt ) ;
	i = 0 ;
	while (( ch = read_char () ) != '\n' )
	{
		/* Handle backspaces */

		if (( ch == '\b' ) && ( i != 0 ))
			--i ;

		/* Convert Uppercase to Lowercase */

		if (( ch >= 'A' ) && ( ch <= 'Z' ))
			ch = ch - 'A' + 'a' ;

		/* Handle Alpha-numeric Characters */

		if (( ch >= 'a' ) && ( ch <= 'z' ) && ( i < NAME_SIZE ))
			name[i++] = ch ;
		if (( ch >= '0' ) && ( ch <= '9' ) && ( i < NAME_SIZE ))
			name[i++] = ch ;

		/* Handle Pathname Characters */

		if ((ch == '/' || ch == ':' || ch == '.') && (i < NAME_SIZE))
			name[i++] = ch ;

		/*
		**	CambZ: and those of Panos's names, such as
		**	"adfs::0.$.games.advent1-dat": "-" before the type, "$" the
		**	root, "&" the user's directory, "@" the current one.
		*/

		if (( ch == '-' || ch == '$' || ch == '&' || ch == '@' || ch == '_' )
			&& ( i < NAME_SIZE ))
			name[i++] = ch ;
	}
	name[i] = '\0' ;
	if ( i == 0 )
	{
		display ( "Bad Filename. Try Again...\n" ) ;
		return ( FALSE ) ;
	}
	return ( TRUE ) ;
}

/*
**	CambZ: a saved game is written and read through "save_open",
**	"save_put", "save_get" and "save_close". On Panos it is made in memory
**	and saved in one go with "SaveFile", and read with "LoadFile", as the
**	story is: run from a command file, Panos's "fopen" fails. The file is
**	the same on every machine: the dynamic memory, then the stack, its
**	pointers and the program counter, a word at a time, high byte first.
*/

#ifdef	HOST

static FILE		*save_file		= (FILE *)0 ;

#else

extern int		SaveFile () PANOS_ASM ;

static char		*save_bytes		= (char *)0 ;
static long		save_length		= 0L ;
static long		save_at			= 0L ;
static boolean	save_writing	= FALSE ;

#endif	/* HOST */

static boolean
save_open ( writing )
boolean	writing ;
{
	/*
	**	Opens the file named in "name". FALSE if it cannot.
	*/

#ifdef	HOST

	if ( writing )
		save_file = fopen ( name,WRITE_STRING ) ;
	else
		save_file = fopen ( name,READ_STRING ) ;
	return ( save_file != (FILE *)0 ) ;

#else

	extern word					save_blocks ;

	struct panos_file_data		information ;
	struct panos_binary_time	date ;

	save_length = (long)save_blocks * (long)BLOCK_SIZE
		+ ( (long)STACK_SIZE_N + 4L ) * 2L ;
	if (( save_bytes = (char *)MALLOC ( save_length )) == (char *)0 )
		return ( FALSE ) ;
	save_at = 0L ;
	save_writing = writing ;
	if ( writing )
		return ( TRUE ) ;
	if (( GetFileInformation ( &information,&date,name,strlen ( name )) < 0 )
		|| ( (long)information.length != save_length )
		|| ( LoadFile ( name,strlen ( name ),(unsigned int)save_length,save_bytes ) < 0 ))
	{
		FREE ( save_bytes ) ;
		save_bytes = (char *)0 ;
		return ( FALSE ) ;
	}
	return ( TRUE ) ;

#endif	/* HOST */
}

static boolean
save_put ( ptr,length )
char	*ptr ;
long	length ;
{
	/*
	**	Returns TRUE if an Error Occurred.
	*/

#ifdef	HOST

	return ( (long)fwrite ( ptr,1,(int)length,save_file ) != length ) ;

#else

	if ( save_at + length > save_length )
		return ( TRUE ) ;
	while ( length > 0L )
	{
		save_bytes[save_at++] = *ptr++ ;
		--length ;
	}
	return ( FALSE ) ;

#endif	/* HOST */
}

static boolean
save_get ( ptr,length )
char	*ptr ;
long	length ;
{
	/*
	**	Returns TRUE if an Error Occurred.
	*/

#ifdef	HOST

	return ( (long)fread ( ptr,1,(int)length,save_file ) != length ) ;

#else

	if ( save_at + length > save_length )
		return ( TRUE ) ;
	while ( length > 0L )
	{
		*ptr++ = save_bytes[save_at++] ;
		--length ;
	}
	return ( FALSE ) ;

#endif	/* HOST */
}

static boolean
save_close ()
{
	/*
	**	Returns TRUE if an Error Occurred.
	*/

#ifdef	HOST

	boolean		err ;

	err = ( fclose ( save_file ) != 0 ) ;
	save_file = (FILE *)0 ;
	return ( err ) ;

#else

	boolean		err ;

	err = FALSE ;
	if ( save_writing )
	{
		if (( save_at != save_length )
			|| ( SaveFile ( name,strlen ( name ),(unsigned int)save_length,save_bytes ) < 0 ))
			err = TRUE ;
	}
	FREE ( save_bytes ) ;
	save_bytes = (char *)0 ;
	return ( err ) ;

#endif	/* HOST */
}

boolean
put_word ( number )
word	number ;
{
	/*
	**	Returns TRUE if an Error Occurred.
	*/

	char	c[2] ;

	c[0] = MOST_SIGNIFICANT_BYTE ( number ) ;
	c[1] = LEAST_SIGNIFICANT_BYTE ( number ) ;
	return ( save_put ( c,2L ) ) ;
}

boolean
ld_word ( number )
word	*number ;
{
	/*
	**	Returns TRUE if an Error Occurred.
	*/

	char	c[2] ;

	if ( save_get ( c,2L ) )
		return ( TRUE ) ;
	*number = (( (word)c[0] & 0xFF ) << 8 ) | ( (word)c[1] & 0xFF ) ;
	return ( FALSE ) ;
}

/*
**	CambZ: the auxiliary forms of save and restore (Standard 1.0, 7.6),
**	which games such as SameGame keep their high scores with. "save table
**	bytes name" writes the "bytes" bytes at "table" to a file, and stores
**	1, or 0 if it cannot; "restore table bytes name" reads at most "bytes"
**	of them back, and stores how many, 0 if it cannot. ITF took them for a
**	whole game saved or restored. A name given is a length byte and its
**	characters, such as "SAMEGAME.AUX": CambZ takes up to seven letters and
**	digits before any ".", in lower case, and adds "-txt" ("samegam-txt"):
**	of the types a DFS floppy can hold, not "-dat", which a story is, and
**	often of the same name. With no name it asks for one.
*/

static boolean
aux_name ()
{
	extern byte_ptr	base_ptr ;
	extern word		param_stack[] ;

	byte_ptr		ptr ;
	int				length ;
	int				ch ;
	int				i ;

	if (( (int)(param_stack[0]) < 3 ) || ( param_stack[3] == 0 ))
		return ( FALSE ) ;
	ptr = base_ptr + param_stack[3] ;
	length = (int)(*ptr) & 0xFF ;
	++ptr ;
	i = 0 ;
	while (( length > 0 ) && ( i < 7 ))
	{
		ch = (int)(*ptr) & 0xFF ;
		++ptr ;
		--length ;
		if ( ch == '.' )
			length = 0 ;
		else
		{
			if (( ch >= 'A' ) && ( ch <= 'Z' ))
				ch = ch - 'A' + 'a' ;
			if ((( ch >= 'a' ) && ( ch <= 'z' )) || (( ch >= '0' ) && ( ch <= '9' )))
				name[i++] = (char)(ch & 0xFF) ;
		}
	}
	if ( i == 0 )
		return ( FALSE ) ;
	strcpy ( &name[i],"-txt" ) ;
	return ( TRUE ) ;
}

static Void
aux_save ()
{
	extern byte_ptr	base_ptr ;
	extern word		param_stack[] ;

	char			*table ;
	long			length ;
	boolean			err ;

#ifdef	HOST
	FILE			*file ;
#endif	/* HOST */

	if ( ! aux_name () )
		while ( ! filename ( "Save Filename: " ) ) ;
	table = (char *)( base_ptr + param_stack[1] ) ;
	length = (long)param_stack[2] ;

#ifdef	HOST

	err = TRUE ;
	if (( file = fopen ( name,WRITE_STRING )) != (FILE *)0 )
	{
		err = ( (long)fwrite ( table,1,(int)length,file ) != length ) ;
		if ( fclose ( file ) != 0 )
			err = TRUE ;
	}

#else

	err = ( SaveFile ( name,strlen ( name ),(unsigned int)length,table ) < 0 ) ;

#endif	/* HOST */

	if ( err )
		store ( (word)0 ) ;
	else
		store ( (word)1 ) ;
}

static Void
aux_restore ()
{
	extern byte_ptr	base_ptr ;
	extern word		param_stack[] ;

	char			*table ;
	long			length ;
	long			got ;

#ifdef	HOST

	FILE			*file ;

#else

	struct panos_file_data		information ;
	struct panos_binary_time	date ;
	char						*bytes ;
	long						i ;

#endif	/* HOST */

	if ( ! aux_name () )
		while ( ! filename ( "Restore Filename: " ) ) ;
	table = (char *)( base_ptr + param_stack[1] ) ;
	length = (long)param_stack[2] ;
	got = 0L ;

#ifdef	HOST

	if (( file = fopen ( name,READ_STRING )) != (FILE *)0 )
	{
		got = (long)fread ( table,1,(int)length,file ) ;
		fclose ( file ) ;
	}

#else

	if (( GetFileInformation ( &information,&date,name,strlen ( name )) >= 0 )
		&& ( information.length > 0 )
		&& (( bytes = (char *)MALLOC ( (long)information.length )) != (char *)0 ))
	{
		if ( LoadFile ( name,strlen ( name ),information.length,bytes ) >= 0 )
		{
			got = (long)information.length ;
			if ( got > length )
				got = length ;
			for ( i = 0L ; i < got ; i++ )
				table[i] = bytes[i] ;
		}
		FREE ( bytes ) ;
	}

#endif	/* HOST */

	store ( (word)(got & 0xFFFF) ) ;
}

Void
save_game ()
{
	extern header		data_head ;
	extern byte_ptr		base_ptr ;
	extern word			*stack_base ;
	extern word			*stack_var_ptr ;
	extern word			*stack ;
	extern word			stack_space[] ;
	extern word			pc_page ;
	extern word			pc_offset ;
	extern word			save_blocks ;
	extern word			param_stack[] ;

	boolean				err = FALSE ;
	word				s_offset ;
	int					i ;

	/*
	**	Save a Game.
	**
	**	Swapping Saved Game Files between machines is OK provided the
	**	macro "STACK_SIZE" in file "infocom.h" is the same on each machine.
	**
	**	For the Standard & Enhanced Interpreters:
	**							"ret_value ( FALSE )" -> Save/Restore Error.
	**							"ret_value ( TRUE )"  -> Save/Restore was Ok.
	**
	**	For the PLUS Series Interpreter:
	**							"store ( (word)0 )" -> Save/Restore Error.
	**							"store ( (word)1 )" -> Save was Ok.
	**							"store ( (word)2 )" -> Restore was Ok.
	*/

	if (( data_head.z_code_version >= VERSION_5 ) && ( (int)(param_stack[0]) >= 2 ))
	{
		aux_save () ;
		return ;
	}
	while ( ! filename ( "Save Filename: " ) ) ;
	if ( ! save_open ( TRUE ) )
	{
		if ( data_head.z_code_version <= VERSION_3 )
			ret_value ( FALSE ) ;
		else
			store ( (word)0 ) ;
		return ;
	}
	if ( save_put ( (char *)base_ptr,(long)save_blocks * (long)BLOCK_SIZE ))
		err = TRUE ;

	/*
	**	Save the Stack, Stack Pointers & Program Counter
	*/

	for ( i = 0 ; i < (int)STACK_SIZE ; i++ )
		err |= put_word ( stack_space[i] ) ;
	s_offset = stack_base - stack ;
	err |= put_word ( s_offset ) ;
	s_offset = stack_base - stack_var_ptr ;
	err |= put_word ( s_offset ) ;
	err |= put_word ( pc_page ) ;
	err |= put_word ( pc_offset ) ;

	if ( save_close () )
		err = TRUE ;
	if ( data_head.z_code_version <= VERSION_3 )
	{
		if ( err )
			ret_value ( FALSE ) ;
		else
			ret_value ( TRUE ) ;
	}
	else
	{
		if ( err )
			store ( (word)0 ) ;
		else
			store ( (word)1 ) ;
	}
}

boolean
check ( info )
header	*info ;
{
	extern header	data_head ;

	register int	i ;

	/*
	**
	**	Note:
	**		The parameter "info" is of type "header *"
	**		NOT "header_ptr" - these definitions are
	**		different for MSDOS Compilers ("header_ptr" is huge).
	*/

	if ( info -> z_code_version != data_head.z_code_version )
		return ( FALSE ) ;
	if ( info -> mode_bits != data_head.mode_bits )
		return ( FALSE ) ;
	if ( info -> release != data_head.release )
		return ( FALSE ) ;
	for ( i = 0 ; i < 6 ; i++ )
		if ( info -> serial_no[i] != data_head.serial_no[i] )
			return ( FALSE ) ;
	if ( info -> verify_length != data_head.verify_length )
		return ( FALSE ) ;
	if ( info -> verify_checksum != data_head.verify_checksum )
		return ( FALSE ) ;
	return ( TRUE ) ;
}

Void
restore_game ()
{
	extern header		data_head ;
	extern byte_ptr		base_ptr ;
	extern word			*stack_base ;
	extern word			*stack_var_ptr ;
	extern word			*stack ;
	extern word			stack_space[] ;
	extern word			pc_page ;
	extern word			pc_offset ;
	extern word			save_blocks ;
	extern word			param_stack[] ;

	header				test ;
	boolean				err = FALSE ;
	word				s_offset ;
	int					i ;

	/*
	**	Restore a Saved Game
	**
	**	Swapping Saved Game Files between machines is OK provided the
	**	macro "STACK_SIZE" in file "infocom.h" is the same on each machine.
	**
	**	For the Standard & Enhanced Interpreters:
	**							"ret_value ( FALSE )" -> Save/Restore Error.
	**							"ret_value ( TRUE )"  -> Save/Restore was Ok.
	**
	**	For the PLUS Series Interpreter:
	**							"store ( (word)0 )" -> Save/Restore Error.
	**							"store ( (word)1 )" -> Save was Ok.
	**							"store ( (word)2 )" -> Restore was Ok.
	*/

	if (( data_head.z_code_version >= VERSION_5 ) && ( (int)(param_stack[0]) >= 2 ))
	{
		aux_restore () ;
		return ;
	}
	while ( ! filename ( "Restore Filename: " ) ) ;
	if ( ! save_open ( FALSE ) )
	{
		if ( data_head.z_code_version <= VERSION_3 )
			ret_value ( FALSE ) ;
		else
			store ( (word)0 ) ;
		return ;
	}
	if ( save_get ( (char *)base_ptr,(long)save_blocks * (long)BLOCK_SIZE ))
		err = TRUE ;

	/*
	**	Restore Stack, Stack Pointers & Program Counter
	*/

	for ( i = 0 ; i < (int)STACK_SIZE ; i++ )
		err |= ld_word ( &stack_space[i] ) ;
	err |= ld_word ( &s_offset ) ;
	stack = stack_base - s_offset ;
	err |= ld_word ( &s_offset ) ;
	stack_var_ptr = stack_base - s_offset ;
	err |= ld_word ( &pc_page ) ;
	err |= ld_word ( &pc_offset ) ;

	if ( save_close () )
		err = TRUE ;

	/*
	**	Check the validity of the restored game file.
	*/

	assign ( &test,base_ptr ) ;
	if (( ! err ) && check ( &test ))
	{
		init_interpreter ( FALSE ) ;
		if ( data_head.z_code_version <= VERSION_3 )
			ret_value ( TRUE );
		else
			store ( (word)2 ) ;
	}
	else
	{
		display ( "Wrong Game or Version ...\nRestarting ...\n" ) ;
		restart () ;
	}
}

/*
**	Scripting Routines and Variables.
*/

FILE		*script_file		= (FILE *)0 ;
byte_ptr	script_status_ptr = (byte_ptr)0;

Void
init_script ()
{
	extern byte_ptr		base_ptr ;
	extern byte_ptr		script_status_ptr ;
	extern boolean		script_on ;

	script_status_ptr = (byte_ptr) &(((header_ptr)base_ptr) -> script_status) ;
	script_status_ptr++ ;
	script_on = FALSE ;
}

boolean
open_script ()
{
	extern char		name[] ;
	extern FILE		*script_file ;

	while ( ! filename ( "Script Filename: " ) ) ;
	if (( script_file = fopen ( name,APPEND_STRING )) == (FILE *)0 )
		return ( FALSE ) ;
	return ( TRUE ) ;
}

Void
close_script ()
{
	extern FILE		*script_file ;

	if ( script_file != (FILE *)0 )
	{
		if ( fclose ( script_file ) )
			display ( "Cannot Close Script File\n" ) ;
		script_file = (FILE *)0 ;
	}
}

Void
script_char ( c )
char	c ;
{
	extern header	data_head ;
	extern FILE		*script_file ;
	extern boolean	disable_script ;
	extern boolean	script_on ;
	extern byte_ptr	script_status_ptr ;

	if ( data_head.z_code_version <= VERSION_3 )
	{
		if (( script_on ) && (( *script_status_ptr & SCRIPT_MODE_ON ) == 0 ))
		{
			script_on = FALSE ;
			data_head.script_status &= SCRIPT_MODE_OFF ;
			close_script () ;
			return ;
		}
		if (( ! script_on ) && ( *script_status_ptr & SCRIPT_MODE_ON ))
		{
			/*
			**	We must temporarily turn off the "SCRIPT_MODE" bit that
			**	is pointed to by "script_status_ptr" because "script_on"
			**	must remain "FALSE" until the script file is open and
			**	"open_script ()" calls "filename ()" which calls
			**	"read_char ()" which calls this routine which will try to
			**	open a script file by calling "open_script ()" ...
			**
			**	The "SCRIPT_MODE" bit is turned back on if the script file
			**	is successfully opened.
			*/

			*script_status_ptr &= SCRIPT_MODE_OFF ;
			if (( script_on = open_script () ) == TRUE )
			{
				*script_status_ptr |= SCRIPT_MODE_ON ;
				data_head.script_status |= SCRIPT_MODE_ON ;
			}
		}
	}

	if (( script_on ) && ( ! disable_script ) && ( c >= 6 ))
		putc ( c,script_file ) ;
}
