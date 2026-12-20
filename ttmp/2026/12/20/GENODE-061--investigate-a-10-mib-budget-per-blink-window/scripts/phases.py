"""GENODE-061 named cuts in the host and the renderer, on pinned sources only."""
from pathlib import Path


def edit(src, *edits):
    for old, new in edits:
        if src.count(old) != 1:
            raise ValueError('expected one source match for ' + repr(old))
        src = src.replace(old, new)
    return src


def checkpoint(label, line, indent='  '):
    return line, line + '\n' + indent + f'phase61("{label}");'


def host(src):
    read_html = ('auto html = studio_document();' if 'auto html = studio_document();' in src
                 else 'auto html = read("/index.html");')
    return edit(src,
        ('namespace Local {', Path(__file__).with_name('phase61.h').read_text() + '\nnamespace Local {'),
        ('    Table_pages::instance(env);', '''    observed_env = &env;
    phase61("host");
    Table_pages::instance(env);
    phase61("pager");'''),
        ('    init_chromium_pool(env);', '''    init_chromium_pool(env);
    observed_pool = true;
    phase61("pools");'''),
        ('        bool desktop = false, atlas = false;', '''        phase61("dispatch");
        bool desktop = false, atlas = false;'''),
        ('            if (atlas) return Atlas::start(env);',
         '            if (atlas) { observed_env = nullptr; return Atlas::start(env); }'),
        ('    }\n    Gui::Top_level_view view {gui};', '''        Genode::log("RASTER61 w=",canvas.w," h=",canvas.h,
                    " bytes=",studio && private_raster ? raster->size() : 0UL);
    }
    Gui::Top_level_view view {gui};'''),
        checkpoint('gui', 'Genode::log("blink starting ", role.c_str(), " ", area.w, "x", area.h);','        '),
        ('        allocate();\n        if (studio)', '''        allocate();
        phase61("surface");
        if (studio)'''),
        ('        ' + read_html, '        phase61("channels");\n        ' + read_html + '\n        phase61("html");'),
        ('        if (studio) blink_focus(0);', '''        phase61("started");
        if (studio) blink_focus(0);'''),
        ('        view.geometry({{0,0},area});', '''        view.geometry({{0,0},area});
        phase61("ready");'''),
        ('            if (presented == 1) sample_heap("presented");',
         '            if (presented == 1) { phase61("presented"); sample_heap("presented"); }'),
        checkpoint('tile', 'Genode::log("blink resized ", area);', '                '),
        ('                sample_heap("window");', '''                phase61("idle");
                sample_heap("window");'''))


def renderer(src):
    playback = 'record.Playback(canvas);'
    if 'raster->consume' in src:
        end = 'if (app->first_paint && first + count == height)'
    else:
        end = 'if (app->first_paint)'
    return edit(src,
        ('namespace blink {', 'extern "C" void phase61(const char*);\nnamespace blink {'),
        ('  if (!StartPlatform(icu_path,', '  phase61("application");\n  if (!StartPlatform(icu_path,'),
        checkpoint('features', 'base::FeatureList::InitInstance("", "");'),
        checkpoint('icu', 'app->Log("Blink ICU ready");'),
        checkpoint('threads', 'base::ThreadPoolInstance::CreateAndStartWithDefaultParams("Blink");'),
        checkpoint('mojo', 'mojo::core::Init();'),
        checkpoint('platform', 'Platform::InitializeBlink();'),
        checkpoint('scheduler', 'base::DiscardableMemoryAllocator::SetInstance(cache.get());'),
        checkpoint('resources', 'app->Log("Blink resources ready");'),
        checkpoint('controller', 'blink::Initialize(&app->platform, &app->binders, app->scheduler.get());'),
        checkpoint('group', '->CreateAgentGroupScheduler();'),
        checkpoint('page', 'app->page->UpdateColorProvidersForTest();'),
        checkpoint('frame', 'frame.SetView(MakeGarbageCollected<LocalFrameView>(frame, app->size));'),
        checkpoint('initial', 'ukm::kInvalidSourceId, KURL());'),
        checkpoint('modules', 'CoreInitializer::GetInstance().ProvideModulesToPage(*app->page, "");'),
        checkpoint('buffer', 'data->Append(html, length);'),
        checkpoint('context', 'app->Log("Blink main world bound");', '    '),
        checkpoint('document', 'frame.ForceSynchronousDocumentInstall(AtomicString("text/html"), data);'),
        checkpoint('focus', '  blink_focus(1);\n  blink_pump();'),
        ('  cc::PaintRecord record = view.GetPaintRecord();',
         '  cc::PaintRecord record = view.GetPaintRecord();\n  if (app->first_paint) phase61("layout");'),
        (playback, playback + ' ' + end + ' phase61("paint");'))


def controller(src):
    return edit(src,
        ('namespace blink {', 'extern "C" void phase61(const char*);\nnamespace blink {'),
        ('Platform::InitializeMainThread(platform, main_thread_scheduler);\n  InitializeCommon(platform, binders);\n  V8Initializer::InitializeMainThread();',
         '''Platform::InitializeMainThread(platform, main_thread_scheduler);
  phase61("main_thread");
  InitializeCommon(platform, binders);
  V8Initializer::InitializeMainThread();'''),
        checkpoint('core', 'GetBlinkInitializer().Initialize();'),
        checkpoint('isolate_holder', 'blink::V8ContextSnapshot::GetReferenceTable(), js_command_line_flag);'),
        checkpoint('interfaces', 'GetBlinkInitializer().RegisterInterfaces(*binders);'),
        checkpoint('array_buffer', 'WTF::Partitions::InitializeArrayBufferPartition();'))


def v8_initializer(src):
    return edit(src,
        ('namespace blink {', 'extern "C" void phase61(const char*);\nnamespace blink {'),
        checkpoint('isolate', 'scheduler->SetV8Isolate(isolate);'),
        ('  InitializeV8Common(isolate);\n\n  isolate->AddMessageListenerWithErrorLevel(\n      MessageHandlerInMainThread,',
         '''  InitializeV8Common(isolate);
  phase61("initialized_vm");

  isolate->AddMessageListenerWithErrorLevel(
      MessageHandlerInMainThread,'''))
