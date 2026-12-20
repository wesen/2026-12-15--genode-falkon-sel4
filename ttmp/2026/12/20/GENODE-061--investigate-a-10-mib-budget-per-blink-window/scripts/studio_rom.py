"""Trusted Studio experiments with the script from the existing index.html ROM.

The file has a known format produced by studio/build.mjs. This is not a
general HTML tokenizer. Package bytes and the root div are unchanged.
"""
from hashlib import sha256
from phases import edit

EXPECTED = '1504a15095724f0a6179bdcd498250bda9e305d28a4632e49f08d11ea00a515a'


def split(text):
    data = text.encode('utf-8')
    assert data.endswith(b'</script>')
    # React contains the *literal* "<script>" in a JS string. Use the
    # leading delimiter and the single closing delimiter.
    start = data.index(b'<div id="studio"></div><script>') + len(b'<div id="studio"></div><script>')
    js = data[start:-len(b'</script>')]
    assert js and js.isascii() and b'</script>' not in js
    assert sha256(js).hexdigest() == EXPECTED
    return start, len(js)


def bind(sources, copy_script=False):
    name = 'renderer/document.h'
    marker = '  const char *(*paste)(void *, size_t *);'
    sources[name] = edit(sources[name], (marker, marker + '''
  /* If supplied, these ASCII bytes remain in the original, unmodified
     Studio ROM throughout this process's lifetime. */
  const char *studio_script;
  size_t studio_length;'''))
    name = 'src/app/blink_window/main.cc'
    sources[name] = edit(sources[name], ('    unsigned presented = 0;', '''
    Genode::Constructible<Genode::Attached_rom_dataspace> studio_rom;
    std::string studio_document() {
        if (role != "studio") return read("/index.html");
        size_t start = 0, len = 0;
        env.with_config([&] (Genode::Node const &config) {
            start = config.attribute_value("script_offset", 0UL);
            len = config.attribute_value("script_bytes", 0UL);
        });
        studio_rom.construct(env, "index.html");
        if (!studio_rom->valid()) throw Failure {"missing Studio ROM"};
        auto const size = studio_rom->size();
        if (!len || start < 8 || start > size || len > size - start ||
            size - start - len < 9)
            throw Failure {"invalid Studio script extent"};
        auto const *base = studio_rom->local_addr<char const>();
        auto const *data = base + start;
        if (std::memcmp(data - 8, "<script>", 8) ||
            std::memcmp(data + len, "</script>", 9))
            throw Failure {"invalid Studio script delimiters"};
        for (size_t i=0; i<len; ++i)
            if (static_cast<unsigned char>(data[i]) > 127)
                throw Failure {"non-ASCII Studio script"};
        callbacks.studio_script = data;
        callbacks.studio_length = len;
        return std::string(base, start) + "genode.startStudio()</script>";
    }
    unsigned presented = 0;'''), ('auto html = read("/index.html");', 'auto html = studio_document();'))
    name = 'renderer/document.cc'
    sources[name] = edit(sources[name],
        ('  base::TimeTicks click_time;', '''  base::TimeTicks click_time;
  bool studio_attempted = false;
  bool studio_started = false;'''),
        ('  static void Log(Arguments args) {', '''  // Only the pinned, trusted top-level Studio document receives this
  // callback. Nothing supplied by its JS chooses the bytes to compile.
  class StudioSource final : public v8::String::ExternalOneByteStringResource {
   public:
    const char* data() const override { return app->callbacks.studio_script; }
    size_t length() const override { return app->callbacks.studio_length; }
  };

  static void StartStudio(Arguments args) {
    auto* isolate = args.GetIsolate();
    auto ctx = isolate->GetCurrentContext();
    if (ctx != app->main_world.Get(isolate) || app->studio_attempted)
      return;
    app->studio_attempted = true;
    if (!app->callbacks.studio_length ||
        app->callbacks.studio_length > v8::String::kMaxLength)
      return;
    v8::Local<v8::String> source;
    v8::Local<v8::Script> script;
    if (!v8::String::NewExternalOneByte(isolate, new StudioSource).ToLocal(&source)
        || !source->IsExternalOneByte()
        || !v8::Script::Compile(ctx, source).ToLocal(&script)
        || script->Run(ctx).IsEmpty())
      return;
    app->studio_started = true;
    app->Log("Studio ran the external source in the main world");
  }

  static void Log(Arguments args) {'''),
        ('    bind("identity", Identity);', '''    bind("identity", Identity);
    if (app->callbacks.studio_script) bind("startStudio", StartStudio);'''),
        ('  app->Log("Blink inline HTML parsed");', '''  if (app->callbacks.studio_script && !app->studio_started) {
    app->Log("Studio script did not run");
    return false;
  }
  app->Log("Blink inline HTML parsed");'''))

    if copy_script:
        # Keep the compact HTML, exact ROM extent and main-world execution.
        # Vary only V8's source ownership to isolate the inline parser cost.
        sources[name] = edit(sources[name],
            ('''v8::String::NewExternalOneByte(isolate, new StudioSource).ToLocal(&source)
        || !source->IsExternalOneByte()''',
             '''v8::String::NewFromOneByte(isolate,
                reinterpret_cast<uint8_t const *>(app->callbacks.studio_script),
                v8::NewStringType::kNormal,
                static_cast<int>(app->callbacks.studio_length)).ToLocal(&source)
        || source->IsExternalOneByte()'''),
            ('Studio ran the external source', 'Studio ran the copied source'))
