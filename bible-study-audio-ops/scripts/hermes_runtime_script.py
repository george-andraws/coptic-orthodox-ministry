#!/usr/bin/env python3
"""Use the installed Hermes bootstrap, fail closed on launcher changes."""
import json,subprocess,sys
command=json.loads(subprocess.check_output(['hermes','--print-runtime-command'],text=True))
marker="runpy.run_module('hermes_cli.main', run_name='__main__', alter_sys=True)"
if not isinstance(command,list) or len(command)<4 or marker not in command[3]:raise RuntimeError('Unexpected Hermes runtime launcher; inspect before execution')
command[3]=command[3].replace(marker,"sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')")
subprocess.run(command+sys.argv[1:],check=True)
