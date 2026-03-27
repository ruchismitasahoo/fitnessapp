Set objShell = CreateObject("WScript.Shell")
objShell.Run "py -3 manage.py runserver 0.0.0.0:8000", 0, False
