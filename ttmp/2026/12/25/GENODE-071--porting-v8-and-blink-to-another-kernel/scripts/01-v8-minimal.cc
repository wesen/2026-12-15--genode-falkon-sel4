/* The smallest useful V8 program: one thread, no machine code at run time, no
 * files. It measures what V8 asks of the system. See 03-build-and-measure.sh.
 *
 * usage: v8-minimal ICUDTL.DAT [JAVASCRIPT [V8-FLAGS]] */
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <libplatform/libplatform.h>
#include <string>
#include <sys/random.h>
#include <unicode/udata.h>
#include <unistd.h>
#include <v8.h>

/* A line that strace shows between the calls before and after it. */
static void mark(char const *s) { if (write(2, s, strlen(s))) { } }

int main(int argc, char **argv)
{
    if (argc < 2) return 2;
    std::ifstream file(argv[1], std::ios::binary);
    static std::string const icu((std::istreambuf_iterator<char>(file)), {});
    char const *source = argc > 2 ? argv[2]
        : "let a = []; for (let i = 0; i < 300000; i++) a.push({i, s: 'x' + i});"
          "a = a.filter(o => /7$/.test(o.s)); [1, 2, 3].map(x => x * a.length).join()";

    mark("== start\n");
    auto const begin = std::chrono::steady_clock::now();
    v8::V8::SetFlagsFromString("--single-threaded --jitless");
    if (argc > 3) v8::V8::SetFlagsFromString(argv[3]);
    auto const platform = v8::platform::NewSingleThreadedDefaultPlatform();
    UErrorCode status = U_ZERO_ERROR;
    udata_setCommonData(icu.data(), &status);
    udata_setFileAccess(UDATA_ONLY_PACKAGES, &status);
    if (U_FAILURE(status)) return 1;
    v8::V8::SetEntropySource([] (unsigned char *p, size_t n) { return getrandom(p, n, 0) == ssize_t(n); });
    v8::V8::InitializePlatform(platform.get());
    v8::V8::Initialize();
    mark("== isolate\n");

    v8::Isolate::CreateParams params;
    params.array_buffer_allocator = v8::ArrayBuffer::Allocator::NewDefaultAllocator();
    params.constraints.set_max_old_generation_size_in_bytes(48 << 20);
    auto *const isolate = v8::Isolate::New(params);
    {
        v8::Isolate::Scope in(isolate);
        v8::HandleScope handles(isolate);
        auto const context = v8::Context::New(isolate);
        v8::Context::Scope scope(context);
        mark("== script\n");
        auto const ready = std::chrono::steady_clock::now();
        v8::TryCatch caught(isolate);
        v8::Local<v8::Script> script;
        v8::Local<v8::Value> value;
        if (!v8::Script::Compile(context, v8::String::NewFromUtf8(isolate, source).ToLocalChecked()).ToLocal(&script)
         || !script->Run(context).ToLocal(&value)) {
            printf("exception: %s\n", *v8::String::Utf8Value(isolate, caught.Exception()));
            return 1;
        }
        auto ms = [] (auto t) { return std::chrono::duration<double, std::milli>(t).count(); };
        printf("%s\nready %.1f ms, script %.1f ms\n", *v8::String::Utf8Value(isolate, value),
               ms(ready - begin), ms(std::chrono::steady_clock::now() - ready));
    }
    mark("== end\n");
    fflush(stdout);
    _exit(0);
}
