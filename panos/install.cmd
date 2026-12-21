$ .key Dir[adfs::0.$.cambz]
$ . Copy the source of CAMBZ, and its title screen, from the floppy in drive 0,
$ . both sides, to a hard disc.
$ .    install                         copies it to adfs::0.$.cambz
$ .    install -dir adfs::0.$.games    or to another directory
$ create -dir <Dir> -force
$ copy dfs::0.*-c,dfs::0.*-h,dfs::2.*-c -to <Dir> -force
$ copy dfs::0.build-cmd -to <Dir> -force
$ copy dfs::2.title-dat -to <Dir> -force
$ set dir <Dir>
$ .echo CAMBZ source is in <Dir>, now the current directory. Type: build
