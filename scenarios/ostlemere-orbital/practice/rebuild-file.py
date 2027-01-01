import sys
f = open(sys.argv[2], "wb")
for line in open(sys.argv[1]):
    offset, data = line.split()
    f.seek(int(offset)); f.write(bytes.fromhex(data))
