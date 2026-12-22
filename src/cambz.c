/*
**	File:	infocom.c
**
**	(C)opyright 1987-1992 InfoTaskforce.
*/

#include	"infocom.h"
#include	"version.h"

int
main ( argc,argv )
int		argc ;
char	*argv[] ;
{
	extern boolean	attribute ;
	extern boolean	debug ;
	extern boolean	echo_in ;
	extern boolean	enhanced ;
	extern boolean	pre_load ;
	extern boolean	no_more ;
	extern boolean	alternate_prompt ;
	extern boolean	xfer ;
	extern boolean	stop ;
	extern int		sig_async ;
	extern int		sig_action ;

	extern boolean	batch ;
	extern FILE		*batch_input ;
	extern char		*program_path ;
	extern char		*story_path ;

	word			opt		= NO_OPTIONS ;
	int				i ;
	int				arg ;
	char			*input_name	= (char *)0 ;
	boolean			want_input ;

	/*
	**	CambZ: options may be in several arguments, and "-i" takes the
	**	next argument as the name of a file of commands. The story file
	**	is the last argument.
	*/

	program_path = argv[0] ;
	for ( arg = 1 ; ( arg < argc ) && ( argv[arg][0] == '-' ) ; arg++ )
	{
				want_input = FALSE ;
				i = 0 ;
				while ( argv[arg][++i] != '\0' )
				{
					switch ( argv[arg][i] )
					{
						case 'b':
									batch = TRUE ;
									echo_in = TRUE ;
									no_more = TRUE ;
									break ;
						case 'i':
									want_input = TRUE ;
									break ;
						case 'a':
									attribute = TRUE ;
									break ;
						case 'd':
									debug = TRUE ;
									break ;
						case 'e':
									echo_in = TRUE ;
									break ;
						case 'h':
									opt |= HEAD_INFO ;
									break ;
						case 'l':
									pre_load = TRUE ;
									break ;
						case 'm':
									no_more = TRUE ;
									break ;
						case 'n':
									enhanced = TRUE ;
									break ;
						case 'o':
									opt |= OBJECTS ;
									break ;
						case 'p':
									alternate_prompt = TRUE ;
									break ;
						case 'r':
									opt |= TREE ;
									break ;
						case 's':
									opt |= SHOW_PROPS ;
									break ;
						case 't':
									xfer = TRUE ;
									break ;
						case 'v':
									opt |= VOCABULARY ;
									break ;
						case 'x':
									opt |= EXTENDED_VOCAB ;
									break ;
						default :
									printf ( "Unrecognised Option: %c\n",argv[arg][i] ) ;
					}
				}
				if ( want_input && ( arg + 1 < argc ))
					input_name = argv[++arg] ;
	}
	if ( arg == argc - 1 )
	{
		if ( input_name != (char *)0 )
		{
			if (( batch_input = fopen ( input_name,READ_STRING )) == (FILE *)0 )
			{
				printf ( "Failed to Open File %s\n",input_name ) ;
				return ( 1 ) ;
			}
		}
		INIT_SIGNAL () ;
		story_path = argv[arg] ;

		/*
		**	Before the story is opened, so that a title can be shown
		**	while it loads.
		*/

		INIT_IO () ;
		if ( open_file ( argv[arg] ) )
		{
			if ( stop == FALSE )
			{
				init () ;
				if ( opt )
				{
					sig_async = SH_NO_IO ;
					if ( sig_action != SH_NO_SIGNAL )
						SIGNAL_QUIT ( sig_action ) ;
					options ( opt ) ;
					sig_async = SH_EXIT ;
					deallocate () ;
				}
				else
				{
					if ( stop == FALSE )
					{
						init_interpreter ( TRUE ) ;
						sig_async = SH_NORMAL ;
						if ( sig_action != SH_NO_SIGNAL )
							SIGNAL_QUIT ( sig_action ) ;
						execute_opcode () ;
					}
					sig_async = SH_EXIT ;
					deallocate () ;
				}
			}
			EXIT_IO () ;
			close_script () ;
			close_file () ;
		}
		else
		{
			EXIT_IO () ;
			printf ( "Failed to Open File %s\n",argv[arg] ) ;
		}
	}
	else
		usage ( argv[0] ) ;
	if ( sig_action != SH_NO_SIGNAL )
		SIGNAL_QUIT ( sig_action ) ;

	return ( 0 ) ;
}

Void
usage ( program_name )
char	*program_name ;
{
	printf ( "CambZ %s, ITF 4.02 for Panos\n",CAMBZ_VERSION ) ;
	printf ( "Usage: %s [-abdehlmnoprstvx] [-i commands] <filename>\n",program_name ) ;
	exit ( 0 ) ;
}
