/* A Genode component with the ROM and Timer routes of a packaged Tasks UI.
 * No Blink, GUI, worker traffic, or emulation of C library calls. */
#include <base/component.h>
#include <base/attached_rom_dataspace.h>
#include <base/log.h>
#include <timer_session/connection.h>

namespace {

void sample(Genode::Env &env, char const *stage)
{
    auto const s = env.pd().stats();
    Genode::log("NATIVE62 stage=", stage, " used=", s.ram.used.value,
                " caps=", s.caps.used.value);
}

struct Probe : Genode::Noncopyable
{
    Genode::Env &env;
    Genode::Attached_rom_dataspace role { env, "role" };
    Genode::Attached_rom_dataspace html { env, "index.html" };
    Genode::Attached_rom_dataspace icu { env, "icudtl.dat" };
    Genode::Attached_rom_dataspace resources { env, "blink_resources.pak" };
    Genode::Attached_rom_dataspace strings { env, "blink_strings_en-US.pak" };
    Timer::Connection timer { env };

    void tick()
    {
        Genode::size_t n = 0;
        auto const *p = role.local_addr<char const>();
        while (n < role.size() && p[n]) ++n;
        Genode::log("NATIVE62 role_bytes=", n, " role_mapping=", role.size(),
                    " html_mapping=", html.size(), " icu_mapping=", icu.size(),
                    " resources_mapping=", resources.size(),
                    " strings_mapping=", strings.size());
        sample(env, "callback");
    }

    Genode::Signal_handler<Probe> signal { env.ep(), *this, &Probe::tick };

    explicit Probe(Genode::Env &e) : env(e)
    {
        if (!role.valid() || !html.valid() || !icu.valid() ||
            !resources.valid() || !strings.valid()) {
            Genode::error("NATIVE62 missing ROM");
            return;
        }
        timer.sigh(signal);
        sample(env, "mapped");
        timer.trigger_once(250000); /* use Studio's existing pulse interval */
    }
};

} /* anonymous namespace */

void Component::construct(Genode::Env &env)
{
    sample(env, "loaded");
    env.exec_static_constructors();
    sample(env, "ctors");
    static Probe probe(env);
}
