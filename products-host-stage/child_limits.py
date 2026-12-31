import os, resource, sys

# Child process receives fixed invocation only from internal gateway.
resource.setrlimit(resource.RLIMIT_CPU, (45, 46))
resource.setrlimit(resource.RLIMIT_FSIZE, (4 * 1024 * 1024, 4 * 1024 * 1024))
resource.setrlimit(resource.RLIMIT_NOFILE, (128, 128))
os.execvp(sys.argv[1], sys.argv[1:])
