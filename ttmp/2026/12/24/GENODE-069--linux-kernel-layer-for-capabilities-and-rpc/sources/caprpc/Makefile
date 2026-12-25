# SPDX-License-Identifier: GPL-2.0-only
CC ?= cc
CLANG ?= clang
PYTHON ?= python3
CFLAGS ?= -O2 -g
CPPFLAGS += -Iinclude
WARN := -std=gnu11 -Wall -Wextra -Werror
OUT := build
SRC := src/main.c src/context.c src/loader.c src/workers.c src/report.c
HDR := $(wildcard include/*.h)
LIBBPF ?= -l:libbpf.so.1
BPF_FLAGS := -g -O2 -target bpfel -mcpu=v3 -Wall -Werror -Iinclude
.PHONY: all check check-scx scx clean test bench guest qemu kernel module
all: $(OUT)/caprpc $(OUT)/objects

$(OUT):
	mkdir -p $@
$(OUT)/caprpc: $(SRC) $(HDR) | $(OUT)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARN) $(SRC) $(LDFLAGS) -o $@
$(OUT)/caprpc-scx: $(SRC) $(HDR) | $(OUT)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARN) -DWITH_SCX $(SRC) $(LDFLAGS) $(LIBBPF) -o $@
$(OUT)/caprpc.bpf.o: bpf/caprpc.bpf.c include/policy.h | $(OUT)
	$(CLANG) $(BPF_FLAGS) -c $< -o $@
scx: $(OUT)/caprpc-scx $(OUT)/caprpc.bpf.o
	$(OUT)/caprpc-scx --inspect-bpf
$(OUT)/test: tests/test.c src/context.c $(HDR) | $(OUT)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARN) tests/test.c src/context.c $(LDFLAGS) -o $@
check test: all $(OUT)/test $(OUT)/callbacks $(OUT)/device
	$(OUT)/callbacks
	$(OUT)/objects packet 16
	$(OUT)/test
	$(PYTHON) tests/integration.py
	$(PYTHON) tests/examples.py
check-scx: check scx
	$(OUT)/caprpc-scx --policy tracked --depth 2 --samples 50 --warmup 10
bench: all
	$(PYTHON) tools/bench.py
clean:
	rm -f $(OUT)/caprpc $(OUT)/caprpc-scx $(OUT)/caprpc.bpf.o $(OUT)/device \
	    $(OUT)/test $(OUT)/callbacks $(OUT)/init $(OUT)/objects $(OUT)/guest.cpio.gz

KBUILD ?= $(abspath build/linux)
KERNEL ?= $(KBUILD)/arch/x86/boot/bzImage
$(OUT)/init: qemu/init.c | $(OUT)
	$(CC) $(CFLAGS) $(WARN) $< -o $@
guest: scx $(OUT)/objects $(OUT)/test $(OUT)/init $(OUT)/device
	$(PYTHON) qemu/archive.py $(OUT)/guest.cpio.gz $(OUT)/caprpc.bpf.o $(GUEST_EXTRA)
	$(PYTHON) tests/archive.py
kernel:
	bash qemu/kernel.sh "$(LINUX)" "$(KBUILD)"
qemu: guest
	bash qemu/run.sh "$(KERNEL)"

$(OUT)/device: tests/device.c include/caprpc_uapi.h | $(OUT)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARN) $< -o $@
$(OUT)/callbacks: tests/callbacks.c bpf/caprpc.bpf.c include/policy.h | $(OUT)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARN) $< -o $@
module:
	$(MAKE) -C "$(KBUILD)" M="$(abspath kmod)" modules
ifeq ($(DEVICE),1)
guest: module
GUEST_EXTRA := kmod/caprpc.ko
endif
$(OUT)/objects: tools/objects.c include/caprpc_uapi.h | $(OUT)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARN) $< -o $@
