# Native changes made for Blaise

These extend [Native](https://github.com/wischner/native);
`scripts/build/fetch_native.sh` pins the
commit Blaise builds against. A contract added to Native has to work on every
backend, so nothing here is SDL2-only.

## Dependency update — 2026-12-13

The current pin is Native v1.1.6,
`29628ad666e62a595b70ca71714978c7c7ffc720`, the latest upstream tag and
HEAD verified on this date. The OPEN LOOK editor scrollbar fix remains
local. Its patch is rebased onto v1.1.6 and handles editor scrollbar
requests before the new generic canvas-scroll dispatch.

Compiler images were refreshed from Docker Hub: SDL2 1.5.0, X11 1.8.0,
Motif 1.6.0, Window Maker 1.6.0, Haiku 1.4.0 and GEM `latest` (1.8.0).
OPEN LOOK, GTK/elementary and Windows use the Docker contexts shipped with
this Native revision. Their project-local image tags hash the full context,
including patches and SDK installers, to avoid reusing stale images after
a dependency update. SDL2 retains the Dockerfile hash shared with Make.

All ten backends compile and all unit tests pass. Desktop checks pass on
SDL2, X11, Motif and OPEN LOOK; Window Maker and GEM have outstanding
layout assertions. See [platform status](PLATFORM-STATUS.md) for counts
and the physical OPEN LOOK scrollbar validation.

## Previous dependency update — 2026-11-25

The pin at this update was `33ead4375d26271cee36c40910e1d8bde12e7cd2`
("Add app_wnd::set_icon_text() and GEMix desktop program icons."),
the latest upstream commit at this update. It adds `app_wnd::set_icon_text()`
to the previous pin `5643515827b329fcfe7c25caccc2451786c9a962`, which added
`app_wnd::set_icon()` and
includes the OPEN LOOK button-caption and single-line text alignment fixes.
Both previous carried patches have been removed. The editor scrollbar fix
below is carried separately until included upstream.
The fetch helper now preserves `--update` before assembling the patch list,
so `make update-native` actually refreshes the selected ref.

The main and compose windows call `set_icon_text("Blaise")` alongside
`set_icon()`. OPEN LOOK displays this label below the minimized icon even
when the window title changes to a folder or message subject.

The OPEN LOOK debug build passed all 1,507 desktop assertions. An isolated
olwm session with synthetic mail confirmed both X11 icon-name properties
are “Blaise” while the window title is “Inbox - Blaise”; minimizing the
window visibly displayed “Blaise” below the icon. The local capture is
`build/ui-review/icon-label/minimized.png`.

### OPEN LOOK message reader scrollbar

`openlook-code-edit-scrollbar.patch` adds the missing native XView vertical
scrollbar to `code_edit`, the styled control used by the message reader.
The bar appears when the document exceeds the visible rows and hides for
short messages. Native scrollbar requests scroll without moving the caret;
wheel input, caret navigation, text changes and resizing synchronize its
range and thumb. The shared editor clamps scrolling to the last full page.
The patch includes the corresponding Native API and backend documentation.

Validation: OPEN LOOK and SDL2 debug builds each pass 1,518 desktop checks,
including long-message range, caret preservation, last-page navigation,
resize and short-message reset. The OPEN LOOK XTest scenario checks that the
native bar is visible, dragging it changes the reader's text pixels, and
opening a short message hides it. The capture
`build/ui-review/ports/linux-openlook-reader-scrolled.png` shows the final
paragraph of the synthetic message after dragging to the bottom.

### Window icon API

`app_wnd::set_icon(std::shared_ptr<const native::img>)` shares an immutable
image and returns the window for chaining. It can be called before creation
(the image is cached and applied during creation) or afterward (the native
window is updated immediately). `get_icon()` returns the shared image;
assigning the same pointer does nothing, and `set_icon(nullptr)` restores
the platform default.

Supply one image, preferably square and at least 64 pixels. Native fits it
into the backend's required sizes without distortion. `img` is neither
copyable nor movable, so a decoded shared image can be initialized as:

```cpp
std::shared_ptr<const native::img> icon(
    new native::img(native::img::load("assets/app.png")));
window.set_icon(icon);
```

Windows uses title-bar/taskbar icons; X11, Motif, OPEN LOOK and Window Maker
use their window-manager icon paths; SDL2 delegates to its video driver.
On macOS only the main window sets the Dock image. Wayland/elementary,
Haiku and GEM cache the image without displaying a per-window icon.
System file dialogs retain their platform-owned chrome.

The upstream references are `include/native/app_wnd.h`, Programming Native
chapter 1's "Window icon" section, and The Book of Native's
`PATTERNS-WINDOWS.md` "Top-level window icons" section, all under
`build/deps/native`. Blaise now calls this API for the main and compose
windows using the embedded `icons.application` resource. Its manifest selects
the 64×64 OPEN LOOK asset for that toolkit and the corrected 32×32 GEM asset
as the default, without backend checks in application code.

## Previous dependency update — 2026-11-24

The previous pin was `f2211faeb8318f2c8b2546c29f0fd496a221fe85`, the latest
upstream commit at this update, after v1.1.0. It includes OPEN LOOK menu
separator spacing, drawing, tab and hosted-text focus fixes. The previous Haiku parent
lookup, Motif split layout and OPEN LOOK pane/focus patches are included
upstream (Motif has further layout improvements), so those patches were removed.
The hosted-text focus repair below is also upstream in `f2211fa`; its
temporary patch has been removed. The carried dependency patches are
`openlook-button-caption.patch` for SDK captions and
`openlook-text-alignment.patch` for vertically centered single-line fields.

Debug builds and all 1,160 desktop assertions passed on SDL2, Motif and
OPEN LOOK. SDL2 subsequently failed its shutdown leak check; see
[platform status](PLATFORM-STATUS.md) for the exact validation scope.

| Change | Why | Backends |
| --- | --- | --- |
| `native::password_edit` | An account dialog must not show passwords, and `text_edit` has no masked mode | All, shared code |

`password_edit` follows `tab_strip`: one shared library-painted control. Masking
is not universal across the toolkits: Athena's `AsciiText` can only hide all echo,
Motif's `XmTextField` needs modify-verify callbacks and SDL2 has no field at all.
So it is a `canvas`, and typing reaches it through the path every backend already
routes for canvases. Its contract is in Native's `ARCHITECTURE.md` section 17, it
is taught in chapter 22 of Programming Native, its decision is recorded in
`docs/notes/CUSTOM.md`, and `check_password_edit` in
`native_ruler_toolbar_tests` covers it on every backend.

Isaac's `tab_strip` is also included in the pinned revision. Both controls are
committed and pushed, so the build fetches them from GitHub.

## OPEN LOOK SDK alignment — 2026-11-24

Updating Native alone left Blaise using the old XView toolkit in the
`wischner/gcc-x86_64-linux-openlook:1.3.1` image (OpenLook revision `107a9a0`).
Platform builds, packaging and F5 now select `native-openlook-sdk:2`, built
from the pinned Native checkout's `scripts/linux/openlook/Dockerfile`.
It uses OPEN LOOK v0.5.0 (`4af2079`) and Native's menu-spacing patch.

The toolkit's compact horizontal menu-button panel policy removes the extra
bottom inset. In isolated olwm sessions using the same Blaise binary, the
menu bar measured 36 pixels with the old SDK and 25 with the new SDK. The
command toolbar measures 24 pixels with two-pixel padding above and below
its item slots; the following search/filter toolbar is a separate 28-pixel
row. Captures and X window geometry are under the ignored
`build/ui-review/openlook-spacing/` directory. The rebuilt debug application
passed all 1,160 desktop assertions with the matching SDK. XTest message
selection and input after resizing/divider dragging also passed, using click
coordinates adjusted for the compact menu bar.

## OPEN LOOK toolbar search — 2026-11-24

The first control in the second toolbar row is message search. Its bottom
border is retained so OPEN LOOK draws the native text-field underline instead
of leaving an invisible empty field. Other toolbar controls keep their shared
right dividers.

The earlier Native revision also kept portable input focus on the toolbar
canvas after clicking its windowless XView text field. Keyboard dispatch then
consumed the text for that canvas before XView could insert it. Native
`f2211fa` now publishes the actual Panel caret item as
the portable focus owner before key dispatch. The fix includes a lifetime check
because transferring focus may invoke application callbacks.

The debug desktop suite passes all 1,160 checks on OPEN LOOK and SDL2
(SDL2 shutdown leak checking disabled as in the platform runner). The physical
OPEN LOOK test
now types `longer` in search, selects the seventh fixture message from the
filtered first row, clears with Ctrl+A/Backspace, and verifies message selection
again before and after window resizing/divider dragging. A local capture is
`build/ui-review/ports/linux-openlook-search.png`.

## Fixed along the way

- Motif's nested split views could loop indefinitely in Xt geometry negotiation
  during startup or resizing. The former `motif-split-layout.patch` applied
  resolved pane geometry directly, positioned native sashes at the same dividers,
  and kept
  collection scrollbars inside their collection rather than adding extra children
  to `XmPanedWindow`. Motif's panes use coordinates within the splitter, since
  this backend has no separate pane host widgets.

- OPEN LOOK rendered all three mail panes at the same frame position because
  its frame-owned collection panels omitted the offsets of intermediate split
  pane hosts. The former `openlook-pane-position-focus.patch` included those
  offsets during creation and repositioning. It also focused the actual child window of an
  XView multiline Panel item, avoiding a null `xv_set` during account-dialog
  tab traversal. Both fixes are now included upstream; their local patches
  were removed.

  On 2026-11-16 both debug builds passed **1,160/1,160 desktop checks**. Actual
  CDE and OPEN LOOK Xephyr sessions also displayed the synthetic inbox, opened
  mail through XTest mouse input, and remained usable after window resizing and
  divider dragging. The desktop width assertion now compares the allocated pane
  width, allowing backends with pane-local origins; it no longer incorrectly
  treats every pane's local right edge as a top-level window coordinate.

- Haiku's virtual table host omitted the child when resolving its parent view.
  A split view needs that child to choose its first or second pane, so opening
  Blaise threw `Haiku: collection requires a created parent.` before the main
  window appeared. The former `haiku-collection-parent.patch` passed
  the collection owner to the existing parent resolver. The pinned Native
  revision now includes this fix; the public API is unchanged.
  On 2026-11-16 the rebuilt debug client fetched all seven fixture messages and
  reached `native::app::main_loop` under GDB on `hotel`. The desktop scenario
  completed with 1,151/1,160 checks passing; the remaining nine assertions concern
  pane width, toolbar height and compose separator width, not startup.

- X11 `split_view`, `panel` and `tab_view` destroyed their widget before their
  children. Outside an Xt dispatch that frees the tree at once, so closing a window
  with nested split views crashed in `XtDestroyWidget`. Isaac found the same fault
  in `canvas`. Blaise's window is the first to nest split views on X11; `valgrind`
  found it. Motif and OPEN LOOK already had the right order.

- SDL2 `font_t::stock` latched on its first call. `code_edit` asks for metrics
  when constructed, before `app::run` initializes SDL2_ttf, so any window with a
  member `code_edit` kept the bitmap font for the whole process. Stock fonts now
  answer with the bitmap font until SDL2_ttf is ready, without latching. A screen
  comparison with Isaac found this; no test had. That also let the stock array
  outlive `TTF_Quit`, so releasing a font now checks `TTF_WasInit`.

## GEM UI integration

### Popup menu separator height

GEM's AES runtime normalizes application menu geometry when `menu_bar()`
installs the tree. Separator height therefore belongs to GEM, not Blaise or
Native. The companion runtime fix uses one seven-pixel separator metric for
application popups and the desktop system menu, including layout and hit
testing. Rebuild and restart the selected GEM runtime to pick up this change;
rebuilding Blaise alone does not replace the server. The local runtime selected
by `build/gem-runtime.path` is described below.

### Unread text and toolbar group spacing

Unread subjects and senders use Native's standard table cell painter with
the same one-pixel overstrike used by `code_edit` for bold field labels.
They retain the system control font, text height, selection colors and
ellipsis behavior; no installed TrueType face is substituted.

Main and compose toolbar group separators use `tool_item::length`, measured
from an icon button after the theme's toolbar height has been applied. Each
separator occupies one button width without introducing fixed dimensions.
GEM draws its divider at the trailing edge of that slot, matching button
borders, so the visible blank cell is also a full button wide.
Native v1.0.5 provides separator lengths, so no patch is carried. Its GEM
theme also makes a separator without an explicit length one button wide.

### Pane edges and resize corner

The mailbox tree keeps only its right border; the summary keeps left/bottom,
and the message pane keeps left/top. Window, toolbar and status edges provide
the remaining enclosure. The split views and both toolbars fill the entire
work width. Layout follows Native's bounds-change hook so programmatic and
interactive resizing both refit the panes. The status bar uses Native's standard
border settings and docks at the work-area bottom. GEM's theme draws a top
rule and full-height part dividers without a bottom rule; an additional
application border mask would erase the bottom pixel of those dividers.

Native's table header painter now honors omitted outer edges instead of
redrawing them as cell borders. Window-owned GEM status bars stop before the
resize corner; the private backend derives its span from AES `wind_calc`.
Nested document status bars and windows with native scroll tracks retain their
existing bounds. These shared fixes have been included since Native v1.0.5,
so no patch is carried.

The published GEM image at digest
`sha256:14c2c1638d545a175a9e16489f32a47a392c2b1ce44e140f1fffba1a96b6b423`
reserved a four-pixel frame outside `WF_WORKXYWH`. Removing a Blaise border
mask restored the last separator pixel inside the 20-pixel status bar, but
could not close the gap between that work area and the actual window border.

The companion GEM runtime fix changes AES window geometry and painting: resizable
windows without scrollbars now have single-pixel right and bottom borders.
A standard resize glyph remains in the bottom-right corner, with top and left
rules; the outer frame supplies its other two edges. AES excludes the corner
from client visible rectangles and reserves its hit area, so repainting cannot
erase the glyph. Windows with scrollbars keep their track geometry, and
windows without SIZER do not gain a resize corner.

The 2026-11-10 validation used a local server built on GEM revision `6e6c606`
(protocol 3), with the compact-frame changes applied, under GEM's
`build/compact-frame/runtime`. The compiler/SDK image was
`wischner/gcc-x86_64-gemix:latest`, resolved to
`sha256:891f7938bf7b468f8c2342fb2bb66d0dd1c2cce91ae10a6026b8c92628be6c09`.
That image did not contain the runtime frame fix. The Native patches in this
repository cannot replace that separate GEM server change.

For local testing, select the built runtime through `GEM_RUNTIME_ROOT` or the
ignored `build/gem-runtime.path`; both platform tests and F5 print the selected
path. See [README](../../README.md#build-and-run). A clean checkout uses the
server from the image unless an override is supplied. Keep the local server's
transport protocol compatible with the SDK client library; substituting an
older server can reintroduce menu or startup failures.

### GEM toolbar consistency

Blaise pins Native v1.1.6 commit
`29628ad666e62a595b70ca71714978c7c7ffc720` in
`scripts/build/fetch_native.sh`. Normal Make, CMake and VS Code builds fetch
this revision automatically; no `NATIVE_ROOT` override is required. A custom
Native checkout must include the shared toolbar and standard-icon APIs.

The search/filter/sort fields use a right divider (search also retains its
bottom border to identify the editable field) and
`tool_item::control_fill_width`, so adjacent controls meet at one separator
without duplicate outer frames. Native still owns control
placement, vertical alignment, focus and dropdown behavior. Native v1.0.5
provides `control_fill_width`; custom Native checkouts must include it too.

- `theme::get_toolbar_height()` exposes the backend's standard band. GEM calls
  `gemctl_chrome_layout`, the same helper Gemscape and Ted use. Both main rows
  and the composer use it after window creation instead of requesting 30 pixels.
- Native owns toolbar insets, square command slots and hosted-control alignment.
  GEM uses full-band slots and one-pixel control insets, preserving the bottom
  rule and full-size 16×16 icons. Shrinking the old layout alone would have
  reduced the image area below 16 pixels.
- Hosted fields respect the toolkit's input minimum. In the tested SDK, GEM
  uses two 20-pixel rows with 18-pixel fields; SDL2 uses a 24-pixel command row
  and a 28-pixel control row to contain its 24-pixel inputs and native insets.
- `standard_icon(standard_icon_id)` centralizes Ted's New, Open, Save, Save As,
  Undo, Cut, Copy and Paste masks. Unsupported commands return null; Blaise
  keeps its resource fallback. The exact artwork and GPL attribution live only
  in Native, not in each application.

### Validation and limits

The final GEM debug build on 2026-11-10 passed **234/234 desktop checks** with
the pinned dependency and checked-in patches, without a `NATIVE_ROOT` override.
The suite covers both toolbar rows, separator widths in main and compose
windows, resized layouts, pane edges, standard icon identity, tree navigation,
table selection/scrolling/column resizing, and existing mail commands.

A Rasta framebuffer check measured all 17 main-toolbar cells, including the
four group separators, at 20 pixels each. Their borders lie at cell edges;
a centered separator rule would make the visible empty cell narrower even
when its layout width is correct. Unread text was checked with fresh synthetic
mail: subjects and senders retain the same system glyph size and use the same
bold treatment as message field names. The local capture is
`build/ui-review/unread-and-separators.png` (not distributed).

The earlier frame check used a real Rasta mouse drag to resize Blaise from
1002×783 to 882×703 outer pixels. Framebuffer checks confirmed toolbar rules
meet the right edge, status separators meet the bottom edge, and the resize
glyph has top/left borders without duplicate bottom/right borders. GEM's
`test_window_frame`, `test_gemd_host` and `test_menu_limits` passed against that
server. Local artifacts are `build/ui-review/final-frame.png` and
`build/ui-review/frame-drag-final/`.

The shared toolbar audit compared GEM and Ted framebuffer bands and all 128
words of the eight reused icon masks. Gemscape's layout was compared in source;
its browser runtime was not exercised. Earlier SDL2 checks predate the final
unread-font and separator changes; see [platform status](PLATFORM-STATUS.md)
for the scope of each recorded run. The F5 fixture and debugger lifecycle checks
are described in [testing](TESTING.md#f5-test-mailbox).

No custom tree/table widget needed replacement. `folder_tree` maps folder IDs
and counts into `native::tree_view`; `summary_table` uses Native's virtual
`table_model` and cell-content hook for bold unread messages. Message styling,
attachment/link handling and mail-specific icons remain application code.
Physical input through every desktop backend was not manually tested; the
automated scenarios use Native's public input entry points.

The controls below were already provided by Native and remain in use:

| Claws used | Blaise uses |
| --- | --- |
| `GtkCMCTree` folder view | `native::tree_view`, derived |
| `GtkCMCTree` message list | `native::table_view` over a `table_model`, derived for bold unread rows |
| `GtkTextView` message view | `native::code_edit`, read-only, with style runs |
| `GtkTextView` compose body | `native::code_edit`, which brings undo |
| Paned layouts | `native::split_view`, nested |
| Toolbars | `native::toolbar` with `tool_kind::control` search and combo boxes |
| Status bar | `native::status_bar` |
| Address completion | `native::combo_box`, `editable` style |
| File chooser | `native::open_file_dialog`, `save_file_dialog` |
| Dialogs | `native::modal_wnd`, `modeless_wnd`, `message_box`, `list`, `text_edit`, `check`, `button` |
| Clipboard | `native::clipboard` |
| Background threads | `native::app::post` |
| Pixmap themes | Native `rc` and `native::resources` |

## Requests for later

- **`native::wnd` has no way to hide a child.** Compose moves its attachment list
  out of the client area instead.
- **No context menus.** Claws relies on them for folder and message actions; here
  every action is in a top-level menu. `canvas`, `tree_view` and `table_view` have
  no context-menu signal, and there is no popup menu control.
- **`code_edit` has no word wrap.** The reading pane hard-wraps body text to 90
  columns before showing it. This is `compose::wrap_text`, so it is the same wrap a
  sent message gets.
- **`code_edit` has no selection-range setter.** Find in Message moves the caret to
  the match but cannot highlight it.
- **No way to open a URL.** A clicked link goes to the clipboard, with a status
  message. A portable `open_url` would replace that.
- **No static text control**, as Isaac also found. Dialogs paint their captions
  through `ui::form_window`.
- **`table_cell` has no font-weight field.** Unread cells use the native
  cell-content hook and overstrike the standard text, matching the existing
  `code_edit` bold treatment without substituting a different font.
- **No application timer.** Automatic mail checks use a `std::jthread` that posts
  through `app::post`.

## Dialog integration (2026-11-15)

The pin used for this review included Native's `vision_edit_form.cpp`,
explicit `set_tab_order`, `focus()` and Enter-as-Tab, and the GEM standalone `form_control_height` metric.
Blaise uses the sample's pattern of resolving metrics after creation, laying out
fields by rows, aligning painted captions, and assigning positive tab orders.
On backends without a standalone form metric it uses `defaults().text_edit_height`:
Native constrains single-line controls to that exact height. Toolbar-hosted
inputs keep their separate compact geometry.

All eight application-owned secondary window types were reviewed and updated;
see [the implementation and validation report](DIALOG-REVIEW.md). Native-owned
file choosers and message boxes retain their library layouts. The backend fixes
listed above are now included upstream; no sibling-checkout override is required.

## Dialog polish — 2026-11-24

The search toolbar has a painted, non-tabbable “Search:” caption (Native has
no label control), the editable underline, then a standard toolbar gap (whitespace on OPEN LOOK).
Application dialog actions share a 96-pixel width and themed height. Accounts
reserves at least 80 pixels for the native multiline signature editor; compose
and Address Book enforce minimum sizes to keep content and actions separated.

Native's sibling checkout `../native` carries the same SDK change as
`openlook-button-caption.patch`. SDK 2 rebuilds XView and OLGX from the pinned
OPEN LOOK source and centers ordinary push-button captions using native font
measurements. Menu rows and menu-mark buttons retain their alignment. Deploy
the matching OLGX runtime with the application. No button painting is added to
Blaise.

OPEN LOOK single-line fields now center their intrinsic XView height within
the allocated row on creation and geometry updates. This aligns search text
with the prompt without moving the prompt. The custom visible search rule was
removed; the theme supplies ordinary toolbar group spacing. The Native fetch
helper cleans its disposable checkout before reapplying patches, including
files introduced by previous patches.
