#!/bin/sh
cd "$(dirname "$0")" && make -s && exec ./pale-timber "$@"
