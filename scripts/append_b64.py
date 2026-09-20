import sys, base64, pathlib
pathlib.Path(sys.argv[1]).open("ab").write(base64.b64decode(sys.argv[2]))
