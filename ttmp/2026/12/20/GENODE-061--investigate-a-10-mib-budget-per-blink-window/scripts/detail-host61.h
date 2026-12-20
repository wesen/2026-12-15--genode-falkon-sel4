// This file lives only in the measured Genode component. No libc logging
// or heap allocations on the Chromium side of the diagnostic callbacks.
extern "C" void pa61(char const *phase, char const *name, size_t mapped,
                     size_t committed, size_t allocated, size_t peak, size_t active,
                     size_t resident, size_t empty, size_t discardable, size_t count)
{
    if (observed_env)
        Genode::log("PA61 stage=",phase," root=",name," mapped=",mapped,
                    " committed=",committed," allocated=",allocated," max=",peak,
                    " active=",active," resident=",resident," empty=",empty,
                    " discardable=",discardable," count=",count);
}

extern "C" void vm61(char const *space, size_t used, size_t capacity, size_t physical)
{
    if (observed_env)
        Genode::log("VM61 space=",space," used=",used," capacity=",capacity,
                    " physical=",physical);
}
