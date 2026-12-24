// Built on uu against libdocument.a of the Linux build, see 08-fetch.sh. Result of three runs:
// V8 12.2.281.28, runtime running after 2.2 ms;Rss:               13560 kB;Pss:               11419 kB;Private_Dirty:      1840 kB;
// V8 12.2.281.28, runtime running after 2.1 ms;Rss:               13784 kB;Pss:               11690 kB;Private_Dirty:      1844 kB;
// V8 12.2.281.28, runtime running after 2.6 ms;Rss:               13684 kB;Pss:               11575 kB;Private_Dirty:      1840 kB;
/* Trial: one V8 isolate that runs the unchanged worker runtime, without Blink. */
#include <v8.h>
#include <libplatform/libplatform.h>
#include <unicode/udata.h>
#include <chrono>
#include <cstdio>
#include <fcntl.h>
#include <fstream>
#include <sstream>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
using Clock = std::chrono::steady_clock;
static std::string slurp(char const *p) { std::stringstream s; s << std::ifstream(p).rdbuf(); return s.str(); }
static void host(v8::FunctionCallbackInfo<v8::Value> const &a) {
    v8::String::Utf8Value op(a.GetIsolate(), a[0]), text(a.GetIsolate(), a[2]);
    printf("host %s: %.90s\n", *op, *text); a.GetReturnValue().Set(true);
}
int main(int argc, char **argv) {
    auto const t0 = Clock::now();
    v8::V8::SetFlagsFromString("--single-threaded");
    auto platform = v8::platform::NewSingleThreadedDefaultPlatform();
    int fd = open(argv[1], O_RDONLY); struct stat st; fstat(fd, &st);
    UErrorCode e = U_ZERO_ERROR; udata_setCommonData(mmap(nullptr, st.st_size, PROT_READ, MAP_SHARED, fd, 0), &e);
    v8::V8::InitializePlatform(platform.get()); v8::V8::Initialize();
    v8::Isolate::CreateParams p; p.array_buffer_allocator = v8::ArrayBuffer::Allocator::NewDefaultAllocator();
    auto *iso = v8::Isolate::New(p);
    v8::Isolate::Scope is(iso); v8::HandleScope hs(iso); auto ctx = v8::Context::New(iso); v8::Context::Scope cs(ctx);
    auto str = [&](std::string const &s) { return v8::String::NewFromUtf8(iso, s.data(), v8::NewStringType::kNormal, int(s.size())).ToLocalChecked(); };
    ctx->Global()->Set(ctx, str("host"), v8::Function::New(ctx, host).ToLocalChecked()).Check();
    v8::TryCatch tc(iso); v8::Local<v8::Value> f;
    if (!v8::Script::Compile(ctx, str(slurp(argv[2]))).ToLocalChecked()->Run(ctx).ToLocal(&f) || !f->IsFunction()) { puts("no function"); return 1; }
    v8::Local<v8::Value> args[] = {str("start"), str("svc_worker")};
    (void)f.As<v8::Function>()->Call(ctx, ctx->Global(), 2, args); iso->PerformMicrotaskCheckpoint();
    printf("V8 %s, runtime running after %.1f ms\n", v8::V8::GetVersion(), std::chrono::duration<double, std::milli>(Clock::now() - t0).count());
    fflush(stdout); std::ifstream r("/proc/self/smaps_rollup"); for (std::string l; std::getline(r, l);) if (l.starts_with("Pss:") || l.starts_with("Private_Dirty") || l.starts_with("Rss")) puts(l.c_str());
    fflush(stdout); _exit(argc < 3);
}
