// Clipboard support for Emscripten + SDL2.
//
// SDL2's Emscripten backend does not implement clipboard (SDL_SetClipboardText/
// SDL_GetClipboardText only read/write an internal C buffer, never touching the
// browser clipboard). With GLFW (pongasoft/emscripten-glfw), clipboard already
// works via its own event listeners, so this code is SDL2-only.
//
// Copy: ImGui's text goes to the browser with navigator.clipboard.writeText.
//
// Paste: the browser pastes, and its 'paste' event stores the text in Module._clipboardText, which ImGui reads via
// GetClipboardText. The next frame sends ImGui its paste shortcut, so the active widget pastes once, as on the
// desktop. SDL cancels the keydown of every Ctrl+key, which would stop the browser's paste: Ctrl+V and Cmd+V never
// reach SDL.
//
// Cmd+key in Safari: Safari sends no keyup for a key pressed with Cmd held. SDL would keep the key down, and ImGui
// would repeat its shortcut (a paste, an undo) until Cmd is released: each such keydown is followed by a keyup.

#include "imgui.h"
#include "js_clipboard_tricks.h"

#if defined(__EMSCRIPTEN__) && defined(HELLOIMGUI_USE_SDL2)

#include <emscripten.h>
#include <string>

static std::string gClipboardBuffer;

static const char* JsClipboard_GetClipboardText(ImGuiContext*)
{
    char* jsText = (char*)EM_ASM_PTR({
        if (!Module._clipboardText) return 0;
        var text = Module._clipboardText;
        var len = lengthBytesUTF8(text) + 1;
        var buf = _malloc(len);
        stringToUTF8(text, buf, len);
        return buf;
    });
    if (jsText) {
        gClipboardBuffer = jsText;
        free(jsText);
    }
    return gClipboardBuffer.c_str();
}

static void JsClipboard_SetClipboardTextImpl(const char* text)
{
    gClipboardBuffer = text ? text : "";
    EM_ASM({
        var str = UTF8ToString($0);
        Module._clipboardText = str;
        if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(str).catch(function(e) {});
        }
    }, text);
}

static void JsClipboard_SetClipboardTextFn(ImGuiContext*, const char* text)
{
    JsClipboard_SetClipboardTextImpl(text);
}


void JsClipboard_Install()
{
    EM_ASM({
        Module._clipboardText = '';
        Module._clipboardPasteRequested = false;

        // A field of the page (imgui_touch's hidden field, on a phone) handles its own keys and pastes
        function isEditable(element) {
            return element instanceof Element && element.closest('input, textarea, [contenteditable]') !== null;
        }

        // A capture listener on window: it runs before SDL's listeners
        window.addEventListener('keydown', function(event) {
            if (!event.isTrusted)
                return;
            var isShortcut = (event.ctrlKey || event.metaKey) && !event.altKey;
            var isPaste = isShortcut && event.key.toLowerCase() === 'v';
            if (isPaste) {
                if (!isEditable(event.target))
                    event.stopImmediatePropagation();  // SDL would cancel it, and the browser would not paste
                return;
            }
            var isModifier = ['Meta', 'Control', 'Shift', 'Alt', 'AltGraph', 'CapsLock'].includes(event.key);
            if (event.metaKey && !isModifier) {
                // The keyup Safari does not send, after SDL has seen the keydown. SDL reads keyCode, which a
                // constructed event leaves at 0.
                var keyup = new KeyboardEvent('keyup', {
                    key: event.key, code: event.code, location: event.location, bubbles: true,
                    ctrlKey: event.ctrlKey, shiftKey: event.shiftKey, altKey: event.altKey, metaKey: true});
                Object.defineProperty(keyup, 'keyCode', {value: event.keyCode});
                Object.defineProperty(keyup, 'which', {value: event.which});
                var target = event.target;
                setTimeout(function() { target.dispatchEvent(keyup); }, 0);
            }
        }, true);

        document.addEventListener('paste', function(event) {
            if (isEditable(event.target))
                return;
            var text = event.clipboardData.getData('text/plain');
            if (text) {
                Module._clipboardText = text;
                Module._clipboardPasteRequested = true;
            }
        });
    });

    auto& platformIO = ImGui::GetPlatformIO();
    platformIO.Platform_GetClipboardTextFn = JsClipboard_GetClipboardText;
    platformIO.Platform_SetClipboardTextFn = JsClipboard_SetClipboardTextFn;
}


// Called each frame. After a browser paste, sends ImGui its paste shortcut: the active widget pastes the text from
// GetClipboardText, with its own filtering and a single undo step.
void JsClipboard_ProcessPasteRequest()
{
    bool isPasteRequested = EM_ASM_INT({
        var isRequested = Module._clipboardPasteRequested;
        Module._clipboardPasteRequested = false;
        return isRequested ? 1 : 0;
    });
    if (!isPasteRequested)
        return;
    // The modifier as the backend sends it: on a Mac, AddKeyEvent swaps Cmd (Super) and Ctrl
    ImGuiIO& io = ImGui::GetIO();
    ImGuiKey shortcutModifier = io.ConfigMacOSXBehaviors ? ImGuiMod_Super : ImGuiMod_Ctrl;
    io.AddKeyEvent(shortcutModifier, true);
    io.AddKeyEvent(ImGuiKey_V, true);
    io.AddKeyEvent(ImGuiKey_V, false);
    io.AddKeyEvent(shortcutModifier, false);
}


void JsClipboard_SetClipboardText(const char* str)
{
    JsClipboard_SetClipboardTextImpl(str);
}

#endif // defined(__EMSCRIPTEN__) && defined(HELLOIMGUI_USE_SDL2)

#if defined(__EMSCRIPTEN__) && defined(HELLOIMGUI_USE_GLFW3)
#include <emscripten.h>

// With GLFW (pongasoft/emscripten-glfw), the clipboard works, but it writes to the browser's clipboard from a
// deferred action: on iOS, that is outside the user activation of the tap, and the browser refuses it. The copy of
// a tap (ImGui replays it two frames after the finger lifted) is still inside the activation: write at once, then
// let GLFW do its part (its own copy of the text, for the paste).
static void (*gGlfwSetClipboardTextFn)(ImGuiContext*, const char*) = nullptr;

static void JsClipboard_SetClipboardTextNow(ImGuiContext* ctx, const char* text)
{
    EM_ASM({
        var str = UTF8ToString($0);
        if (navigator.clipboard && navigator.clipboard.writeText)
            navigator.clipboard.writeText(str).catch(function(e) {});
    }, text ? text : "");
    if (gGlfwSetClipboardTextFn)
        gGlfwSetClipboardTextFn(ctx, text);
}

void JsClipboard_Install()
{
    auto& platformIO = ImGui::GetPlatformIO();
    if (platformIO.Platform_SetClipboardTextFn != JsClipboard_SetClipboardTextNow)
    {
        gGlfwSetClipboardTextFn = platformIO.Platform_SetClipboardTextFn;
        platformIO.Platform_SetClipboardTextFn = JsClipboard_SetClipboardTextNow;
    }
}
#endif // defined(__EMSCRIPTEN__) && defined(HELLOIMGUI_USE_GLFW3)
