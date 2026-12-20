/* Compiled into the private Blink host. C linkage also used from document.cc.
   Keep the probes on the component entrypoint, outside allocator lock scopes. */
#include <dlfcn.h>

namespace {
Genode::Env *observed_env;
bool observed_pool;
}

extern "C" void phase61(char const *name)
{
    if (!observed_env) return;
    auto const s = observed_env->pd().stats();
    Genode::log("PD61 stage=", name, " used=", s.ram.used.value, " caps=", s.caps.used.value);
    using Stats = void (*)(char const *);
    static auto stats = reinterpret_cast<Stats>(dlsym(RTLD_DEFAULT, "ledger61"));
    if (stats) stats(name);
    if (observed_pool) {
        report_chromium_pool();
        report_mappings();
    }
}
