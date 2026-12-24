#include <base/component.h>
#include <base/log.h>
#include <base/heap.h>
#include <base/attached_ram_dataspace.h>
#include <report_session/connection.h>
#include <trace/timestamp.h>
#include <timer_session/connection.h>
using namespace Genode;
/* One RPC to another process: Report::submit at report_rom. */
void Component::construct(Env &env)
{
	Timer::Connection timer { env };
	Report::Connection report { env, "x", 4096 };
	Attached_dataspace ds { env.rm(), report.dataspace() };
	copy_cstring(ds.local_addr<char>(), "x", 2);
	for (unsigned round = 0; round < 5; round++) {
		uint64_t const a = timer.elapsed_us();
		unsigned const n = 20000;
		for (unsigned i = 0; i < n; i++) report.submit(1);
		uint64_t const b = timer.elapsed_us();
		log("RPC ns=", (b - a)*1000/n);
		uint64_t const c = timer.elapsed_us();
		for (unsigned i = 0; i < 500; i++) { Attached_ram_dataspace t { env.ram(), env.rm(), 64*1024 }; *t.local_addr<char volatile>() = 1; }
		log("alloc+map+free 64K ns=", (timer.elapsed_us() - c)*1000/500);
	}
}
