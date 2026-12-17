# Renderer implementation evidence

## Step 1. Select an existing Blink host and measure the build graph

The local application needs to operate on real DOM wrappers inside a Genode component. Chromium already creates an HTML document for the inspector overlay, invokes JavaScript in the document's main world and delivers events through the frame's event handler. I used that implementation as the production reference for this component.

The experiment also measured whether the existing WebEngine outputs could provide a shortcut. Those files helped identify dependencies. They were built with Qt-specific preprocessor settings. The application target uses the newly generated Chromium graph.

### Prompt Context

**User prompt** is recorded verbatim in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** is to establish a Qt-free rendered document as the first graphical process.

**Inferred user intent** is for the application's object graph and the page's object graph to have the same identity in one V8 context.

### What I did

- Read the local Chromium distribution in `build/native-v8/chromium`. Relative Chromium paths in this note begin there.
- Examined `third_party/blink/renderer/core/inspector/inspector_overlay_agent.cc` at lines 346, 1187–1227, 1254, 1330–1403 and 1463–1489. The relevant methods create a nonordinary page, bind an object, dispatch input, update the document lifecycle, retrieve the paint record and invoke a JavaScript function.
- Compared `renderer/core/testing/dummy_page_holder.cc` and the controller's `blink_initializer.cc`. The inspector avoids a mock URL loader. Its `LocalFrame::ForceSynchronousDocumentInstall` is restricted to an initial empty document by a check in `core/frame/local_frame.cc:2375`.
- Created `repos/gems/experiments/blink/renderer/BUILD.gn`. The overlay exposes this directory at `//third_party/blink/genode`. The `document` static library sets `complete_static_lib = true` and uses the Blink `config`, `inside_blink` and `non_test_config` configurations.

### Why

The public simple-thread initializer creates a scheduler whose `CreateAgentGroupScheduler()` returns null in `renderer/platform/scheduler/common/simple_main_thread_scheduler.cc:63`. The implementation uses the normal Chromium renderer scheduler. A separate V8 isolate would require sending values between contexts. Blink owns the graphical application's isolate.

### What worked

The older WebEngine directory was `depot/cproc/bin/x86_64/qt6_webengine/2026-10-27-a.build/qt6/webengine/spec/x86_64/src/core/RelWithDebInfo/x86_64`. From there I used this inventory command.

```sh
ninja -t inputs obj/third_party/blink/renderer/controller/libblink_controller.a
```

The 69,542 inputs included host tools and archives' members. I added the controller archive itself to the set, normalized the absolute paths in the two `QtWebEngineCore_{objects,archives}.rsp` files relative to the output directory, and intersected each list with that set. All 2,678 selected direct objects and 945 archives existed. An `nm -u -A` scan of those inputs found two direct Qt factory references in `obj/ui/ozone/platform/constructor_list.o`. The object references `ui::CreateOzonePlatformQt` and `ui::CreateClientNativePixmapFactoryQt`. That scan did not test whether the final linker would retain those symbols.

The first private GN check with the earlier core audit settings generated 19,585 targets. The second check used the actual `build/blink/tree` overlay and `build/blink/out/args.gn` with a private output directory. The GN executable reported `6.8.3.qtwebengine.qt.io`. The successful private graph generation reported `Done. Made 19229 targets from 3116 files in 55724ms`. The private dotfile contains the following GN statements.

```gn
import("//.gn")
root = "//third_party/blink/genode:document"
```

The `build obj/third_party/blink/genode/libdocument.a: alink` line in `obj/third_party/blink/genode/document.ninja` listed 10,304 object inputs, no nested archives and no `TOOLKIT_QT` define. Selected path prefixes below overlap no other listed prefix. Other prefixes account for the rest.

| Prefix under obj | Objects |
|---|---:|
| third_party/blink/genode | 1 |
| third_party/blink/renderer/controller | 2 |
| third_party/blink/renderer/core | 343 |
| third_party/blink/renderer/platform | 129 |
| third_party/blink/renderer/modules | 241 |
| base | 156 |
| v8 | 215 |
| skia | 1,005 |

### What didn't work

The original WebEngine controller objects included `-DTOOLKIT_QT`. Its generated Ozone constructor list directly referenced the two Qt factories. The non-Qt graph supersedes that candidate. The existing controller and the earlier core audit target also omit the new application source until GN is rooted at `//third_party/blink/genode:document`.

### What I learned

Chromium's controller links modules and performs Blink's V8 setup. Building only the core library would leave that work unfinished. The static-library input set identifies intended target objects more accurately than the transitive `ninja -t inputs` listing.

### What was tricky to build

A GN visibility rule admits the controller's consumers under `//third_party/blink/*`. The private overlay places the new target there. A private output directory isolated the generated check from the controller build running concurrently.

### What warrants a second pair of eyes

The GN graph predicts the archive membership. A final map of the actual Genode ELF must still establish which members were linked. Confirm that the target compile lines and generated code are from the same graph.

### What should be done in the future

Build the active `document` target and capture the final executable and guest evidence in the ticket diary.

### Code review instructions

Compare the renderer target's dependency list with `third_party/blink/renderer/controller/BUILD.gn`. Under a configured Genode source tree the useful checks are these.

```sh
build/native-v8/gn/gn format --dry-run repos/gems/experiments/blink/renderer/BUILD.gn
ninja -C build/blink/out -t query obj/third_party/blink/genode/libdocument.a
```

The second command requires the document graph. The implementation probe used `build/blink-renderer-try/out` for that graph.

### Technical details

The private probe scripts and scratch objects remain under the ignored `build/blink-renderer-try/` directory. The reproducible inputs are the tracked overlay, source target and GN arguments. No prebuilt browser or Chromium executable was run for this experiment.

## Step 2. Compile the application and exercise its boundary with the Genode toolchain

I implemented the document as one translation unit inside Blink's GN graph. A C header separates the Blink translation unit, compiled without C++ exceptions and RTTI, from the Genode component that owns GUI, input, Report and ROM sessions. The renderer retains its document, application bridge and original V8 context on the component entrypoint.

The cross-compiler produced a relocatable object in an isolated experiment. Generated declarations from an existing source build were temporarily required, so this establishes compilation of the C++ calls only. The production build must generate all headers from its own graph.

### Prompt Context

**User prompt** is in [GENODE-005, step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** is to use Chromium's own HTML parser, layout, JavaScript execution, input and software rasterization for the trusted application.

**Inferred user intent** is to retain application objects across service notifications and user actions.

**Revision evidence** for the cross-compiled source is Git blob `9ac442e6183a30206ce42808272afee000e79f7c` from `git hash-object repos/gems/experiments/blink/renderer/document.cc`. The enclosing repository commit is recorded by the integration diary.

### What I did

- Defined the ABI in `renderer/document.h`. The callback table has an opaque pointer, a diagnostic logger, a publisher and a request sender. A separately delivered state message enters the V8 callback as a UTF-8 string. Report and ROM wire formats stay in the Genode component.
- Used Chromium's command line, feature list, ICU file descriptor initialization, thread pool, Mojo core, message pump, renderer scheduler and Blink controller. Blink's initializer creates the V8 isolate. `AppPlatform` loads the packaged English strings and serves CSS through the Chromium resource bundle.
- Created a page and frame with a fixed viewport. `AppFrameClient::DidCreateScriptContext` installs `genode` in the main world before the inline script runs. `LocalFrame::ForceSynchronousDocumentInstall` synchronously installs the UTF-8 document once.
- Exposed `genode.log(text)`, `genode.publish(text)`, `genode.request(text)` and `genode.identity(model, element)`. The identity probe accepts an actual Blink element wrapper, roots both objects on first use, and compares both with V8 strict equality on subsequent calls.
- In `blink_state`, compared the callback's creation context and the active main-world context with the retained context. The callback receives the message via `ScriptController::EvaluateMethodInMainWorld`. No JavaScript source is constructed from the message. The local program assigns `genode.onstate`.
- Passed pointer events to the frame's event handler and keyboard events through Chromium's DOM key conversion helpers. Typed Unicode scalar values are encoded in UTF-16. A single combined keydown with text lets Blink suppress character insertion when a handler consumes the key.
- Rendered into an XRGB8888 buffer through an opaque BGRA raster surface, `LocalFrameView::UpdateAllLifecyclePhases`, and `GetPaintRecord().Playback`. The app validates the stride. The caller owns and bounds the mapping.
- Released all retained V8 handles on script-context release and called `Page::WillBeDestroyed` before dropping the page. The component's Blink platform and gin initialization have process lifetime.

### Why

Setting up a second V8 context for the application would require crossing a context boundary to reach the page. Keeping the binding in the document's main world allows a JavaScript closure to retain the same element. The document receives text messages from other components, each of which owns its own memory.

CPU playback uses an existing Blink paint record and Skia. Accelerated compositing would add a GPU service and a presentation path to this initial implementation. The normal Blink event machinery handles click targeting, focus and form submission.

### What worked

The following project-relative checks were executed from the Genode source tree. The private Python commands use scratch helpers and their results are described below. They are excluded from the product build.

```sh
build/native-v8/gn/gn --version
build/utils/usr/local/genode/tool/25.05/bin/genode-x86-g++ --version
gcc -std=c11 -x c -fsyntax-only repos/gems/experiments/blink/renderer/document.h
python3 build/blink-renderer-try/syntax.py probe fallback
python3 build/blink-renderer-try/syntax.py fallback
python3 build/blink-renderer-try/syntax.py fallback object
nm -g --defined-only build/blink-renderer-try/document.o
nm -uC build/blink-renderer-try/document.o
```

The C header check succeeded. The cross-compiler identified itself as Genode GCC 14.2.0. A small probe calling lifecycle update and Skia playback, the full syntax probe, and the object probe all exited zero with declaration fallback enabled. Chromium's `v8/include/v8-local-handle.h:400` emitted `warning: template-id not allowed for constructor in C++20 [-Wtemplate-id-cdtor]`.

The final isolated object was 211,392 bytes. Its eight global C entrypoints were `blink_start`, `blink_pump`, `blink_paint`, `blink_key`, `blink_pointer`, `blink_focus`, `blink_state` and `blink_stop`. Undefined references included Blink's controller, synchronous document installer, script controller, lifecycle and paint record calls and Skia's surface wrapper. A relocatable object leaves these for the final linker.

### What didn't work

The first direct object check without temporary generated-header fallback was run before the active build had produced its generated headers.

```sh
python3 build/blink-renderer-try/syntax.py object
```

The compiler reported this diagnostic.

```text
../../blink/tree/third_party/perfetto/include/perfetto/base/build_config.h:173:10: fatal error: perfetto_build_flags.h: No such file or directory
```

I confirmed the active `build/blink/out/gen/third_party/perfetto/build_config` directory did not yet exist. Repeating the command with `fallback object` appended the prior WebEngine build's generated-header directories after those of the new graph. The final private dependency file included 121 generated-header entries from the current graph and 1,135 from the prior build. Only the isolated command uses this fallback. Linking the temporary object would mix potentially incompatible declarations.

### What I learned

The HTML user-agent stylesheet is compressed in `blink_resources.pak`. The platform's stub `GetDataResourceString` would supply an empty string. The renderer now checks `IDR_UASTYLE_HTML_CSS` after loading the resource pack. Localized strings use the separate `blink_strings_en-US.pak`.

Chromium defines `SK_USE_DISCARDABLE_SCALEDIMAGECACHE` in `skia/config/SkUserConfig.h`. Its cache calls `base::DiscardableMemoryAllocator::GetInstance()`, so the renderer registers Chromium's process-local POSIX discardable allocator. Genode's weak `madvise` implementation in `repos/libports/src/lib/libc/dummies.cc` can report ENOSYS for the optional MADV_FREE hint. Such pages remain backed. Guest memory usage still requires observation.

### What was tricky to build

The renderer needs generated Mojo and Web IDL declarations as well as normal headers. The scratch check used the `cxx` command in `build/blink/out/toolchain.ninja` and the `defines`, `include_dirs`, `cflags` and `cflags_cc` lines from the private document rule. It asserted `-DINSIDE_BLINK` and rejected `-DTOOLKIT_QT`. It redirected the object and dependency outputs into the isolated directory. The fallback is useful only to identify source-level mistakes while the main graph is still generating files.

### What warrants a second pair of eyes

The caller must keep all calls on the owner entrypoint and defer service notifications until the current callback returns. The main-world API belongs only in the trusted local document. In `core/loader/empty_clients.h`, the default `GetURLLoaderFactory` checks for an unsupported network request. Inline scripts and CSS are required here. No remote page should acquire the local service functions.

### What should be done in the future

Use the full GN build to eliminate all fallback declarations. Record the guest's startup markers, actual paint-operation count, counter before and after input, and the state and identity markers alongside screenshots. Perform the second-window survival test independently.

### Code review instructions

1. Follow `StartPlatform`, `InstallPage` and `AppFrameClient::DidCreateScriptContext` in `renderer/document.cc`.
2. Follow `blink_pointer` and `blink_key` into `third_party/blink/renderer/core/input/event_handler.h` and `keyboard_event_manager.cc:312–391`.
3. Trace `blink_state` into `renderer/bindings/core/v8/script_controller.cc:311` and `blink_paint` into `core/frame/local_frame_view.cc:3990`. Check that the Genode caller refreshes only after successful playback.
4. With the configured document graph, run `ninja -C build/blink/out obj/third_party/blink/genode/document/document.o` and `ninja -C build/blink/out obj/third_party/blink/genode/libdocument.a`. Those production checks remain part of integration.

### Technical details

The resource path passed to startup names `/blink_resources.pak`. The locale file resides in the same directory. The ICU path is `/icudtl.dat`. Bundled Fontconfig reads `/etc/fonts/fonts.conf`. The installation must select local fonts explicitly because the archive's fallback in `third_party/fontconfig/include/config.h` names `/qt/lib/fonts`. The GUI component supplies `/fonts/Vera.ttf` and `/fonts/VeraMono.ttf`.

Expected markers include `Blink main world bound`, `Blink retained the application model and DOM element`, `Blink model and DOM identity verified`, `Blink state callback ran in the original main world` and `Blink first frame, paint ops`. These are expected observations for the guest. This entry records a compiler probe and does not claim those runtime events occurred.
