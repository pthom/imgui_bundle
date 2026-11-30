#include "demo_code_viewer.h"
#include "library_config.h"
#include "api_index.h"
#include "imgui.h"
#include "imgui_internal.h"  // the demo window's storage, ImHashStr: the reveal of a section (spike)
#include "hello_imgui/hello_imgui.h"
#include "hello_imgui/icons_font_awesome_4.h"
#include "ImGuiColorTextEdit/TextEditor.h"
#include "imgui_rich_md/rich_md.h"
#include "imgui_rich_md/backends/code_editor/snippets.h"
#include <string>
#include <map>
#include <vector>
#include <algorithm>
#include <cctype>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <optional>
#include "immapp/browse_to_url.h"
#ifdef __EMSCRIPTEN__
#include <emscripten/emscripten.h>
#include <sys/stat.h>  // mkdir
#endif

// From the bundle's imgui_demo.cpp: the title of a section's window in the demo's menus (Examples, Tools), or null;
// `open` opens it
const char* ShowDemoWindow_MenuSectionWindow(const char* section, bool open);

// U+F08E, external-link in Font Awesome 4 (and 6). hello_imgui's ICON_FA_EXTERNAL_LINK_ALT is U+F35D, a Font Awesome 5
// code that the FA4 font lacks
#define ICON_FA4_EXTERNAL_LINK "\xef\x82\x8e"
// U+F09B, github in Font Awesome 4 (a brand icon: not in hello_imgui's header)
#define ICON_FA4_GITHUB "\xef\x82\x9b"


namespace
{
    // True when the window background is light (a light theme)
    bool IsLightTheme()
    {
        ImVec4 bg = ImGui::GetStyleColorVec4(ImGuiCol_WindowBg);
        return 0.299f * bg.x + 0.587f * bg.y + 0.114f * bg.z > 0.5f;
    }

    // A tint made for a dark background; in a light theme, mixed with white, so that the text reads
    ImVec4 TintForTheme(ImVec4 c, float white)
    {
        if (!IsLightTheme())
            return c;
        return ImVec4(c.x + (1.f - c.x) * white, c.y + (1.f - c.y) * white, c.z + (1.f - c.z) * white, c.w);
    }

    // Tinted tabs: the given colors on a dark background, lighter in a light theme
    void PushTabColors(ImVec4 tab, ImVec4 hovered, ImVec4 selected)
    {
        ImGui::PushStyleColor(ImGuiCol_Tab, TintForTheme(tab, 0.75f));
        ImGui::PushStyleColor(ImGuiCol_TabHovered, TintForTheme(hovered, 0.55f));
        ImGui::PushStyleColor(ImGuiCol_TabSelected, TintForTheme(selected, 0.6f));
    }

    // Tinted buttons (pop 3 colors): less whitened than the tabs in a light theme, so that they stand out of a band
    void PushButtonColors(ImVec4 button, ImVec4 hovered, ImVec4 active)
    {
        ImGui::PushStyleColor(ImGuiCol_Button, TintForTheme(button, 0.5f));
        ImGui::PushStyleColor(ImGuiCol_ButtonHovered, TintForTheme(hovered, 0.4f));
        ImGui::PushStyleColor(ImGuiCol_ButtonActive, TintForTheme(active, 0.3f));
    }

    enum class LoadState { NotLoaded, Loading, Loaded, Failed };

    struct CodeFile
    {
        LoadState cppState = LoadState::NotLoaded;
        LoadState pyState  = LoadState::NotLoaded;
        std::string cppContent;
        std::string pyContent;
        TextEditor cppEditor;
        TextEditor pyEditor;
        std::map<std::string, int> pyMarkers;  // section_name → 1-based line number
        std::string readingSection;  // the breadcrumb's section, in the language shown
        int shownPython = -1;        // the language shown at the last frame (-1: none yet): a switch keeps the section
    };

    std::map<std::string, CodeFile> g_codeFiles;  // Keyed by baseName (all files loaded)
    int g_currentFileIndex = 0;
    int g_pendingScrollLine = -1;
    std::string g_pendingScrollFile;
    std::string g_pendingScrollSection;  // section name from IMGUI_DEMO_MARKER
    bool g_showPython = false;      // Effective display state (may be temporarily overridden by Follow Source)
    bool g_userPrefPython = false;  // User's manual C++/Python preference (radio button)

    // Search state
    bool g_searchBarOpen = false;
    bool g_searchBarJustOpened = false;  // To auto-focus the input
    char g_searchBuffer[256] = "";
    bool g_searchCaseSensitive = true;
    bool g_searchMatchWord = true;
    size_t g_lastMatchOffset = std::string::npos;  // Byte offset of last match found

    bool g_pendingApiSearch = false;  // Trigger search on next frame after switching to API tab
    int g_pendingApiTabIndex = -1;   // Target tab index for pending API search

    // Editor display preferences (apply to whichever editor is currently shown)
    bool g_wordWrap = false;
    bool g_showMinimap = true;
    // Below this width (in em), the code viewer is compact (a phone): no line info, no minimap, a shorter label
    constexpr float kCompactWidthEm = 35.f;
    // One pane at a time (a phone): no line numbers, and a jump scrolls sideways past the indentation (set each frame)
    bool g_narrowLayout = false;
    constexpr float kNarrowCodeFontScale = 0.85f;  // a phone's code, against its other text
    // A jump's line at the top of an editor (a jump moves both languages' editors): in a narrow layout, the editor then
    // scrolls sideways (jumped: the jump was drawn; it scrolled back to the first column, the sideways scroll follows)
    struct PendingDedent { int topLine = 0; bool jumped = false; };
    std::map<const TextEditor*, PendingDedent> g_pendingDedents;

    // The API tab (after the files' tabs): the entry shown, or the candidates of an ambiguous lookup
    ApiRef g_apiCurrent;
    std::vector<ApiRef> g_apiCandidates;
    bool g_pendingApiTabSelect = false;  // select the API tab on the next tab bar
    char g_apiFilter[128] = "";
    bool g_pendingScrollPython = false;  // the pending scroll targets a line of the Python file itself
    bool g_apiTooltips = true;  // a tooltip with the API of the identifier under the mouse
    ApiRef g_pendingDeclRef;    // a "Go to declaration" waiting for its file (the web loads them asynchronously)
    bool g_pendingDeclPython = false;
    bool g_apiRevealPending = false;  // the tree opens and scrolls to the current entry (selected outside the tree)
    std::vector<ApiRef> g_apiHistory;  // the cards read, for back and forward; g_apiHistoryPos is the current one
    int g_apiHistoryPos = -1;

    // Python-only mode state
    bool g_pythonOnlyMode = false;
    std::string g_pythonPackageRoot;  // root of the imgui_bundle Python package
    std::string g_pyDemoCodeDir;     // pythonPackageRoot + "/demos_python/demos_imgui_explorer"

    std::string GetDemoCodeDir()
    {
        if (g_pythonOnlyMode)
            return g_pyDemoCodeDir;
#ifdef IEX_DEMO_CODE_DIR
        return IEX_DEMO_CODE_DIR;
#else
        return {};
#endif
    }

    // Pending match selection (deferred by one frame so horizontal scroll reset takes effect first)
    struct PendingMatch { int startLine, startCol, endLine, endCol; };
    std::optional<PendingMatch> g_pendingMatch;

    bool IsWordChar(char c) { return std::isalnum((unsigned char)c) || c == '_'; }

    bool IsWordBoundary(const std::string& s, size_t pos, size_t len)
    {
        if (pos > 0 && IsWordChar(s[pos - 1])) return false;
        size_t end = pos + len;
        if (end < s.size() && IsWordChar(s[end])) return false;
        return true;
    }

    bool MatchesAt(const std::string& haystack, size_t pos, const std::string& needle, bool caseSensitive)
    {
        if (pos + needle.size() > haystack.size()) return false;
        if (caseSensitive)
            return haystack.compare(pos, needle.size(), needle) == 0;
        for (size_t j = 0; j < needle.size(); ++j)
            if (std::tolower((unsigned char)haystack[pos + j]) != std::tolower((unsigned char)needle[j]))
                return false;
        return true;
    }

    size_t FindInString(const std::string& haystack, const std::string& needle, size_t startPos, bool caseSensitive, bool matchWord)
    {
        for (size_t pos = startPos; pos + needle.size() <= haystack.size(); ++pos)
        {
            if (MatchesAt(haystack, pos, needle, caseSensitive))
            {
                if (!matchWord || IsWordBoundary(haystack, pos, needle.size()))
                    return pos;
            }
        }
        return std::string::npos;
    }

    size_t RFindInString(const std::string& haystack, const std::string& needle, size_t endPos, bool caseSensitive, bool matchWord)
    {
        if (needle.empty()) return std::string::npos;
        size_t searchEnd = std::min(endPos, haystack.size());
        for (size_t i = searchEnd; i > 0; --i)
        {
            size_t pos = i - 1;
            if (MatchesAt(haystack, pos, needle, caseSensitive))
            {
                if (!matchWord || IsWordBoundary(haystack, pos, needle.size()))
                    return pos;
            }
        }
        return std::string::npos;
    }

    // Convert a byte offset in content to a 0-based line number
    int OffsetToLine(const std::string& content, size_t offset)
    {
        int line = 0;
        for (size_t i = 0; i < offset && i < content.size(); ++i)
            if (content[i] == '\n') ++line;
        return line;
    }

    // Convert a byte offset to a 0-based column (chars from start of line)
    int OffsetToColumn(const std::string& content, size_t offset)
    {
        int col = 0;
        for (size_t i = offset; i > 0; --i)
        {
            if (content[i - 1] == '\n') break;
            ++col;
        }
        return col;
    }

    // Convert cursor position to byte offset in content
    size_t CursorToOffset(TextEditor& editor, const std::string& content)
    {
        auto pos = editor.GetMainCursorPosition();
        size_t offset = 0;
        size_t line = 0;
        while (line < pos.line && offset < content.size())
        {
            if (content[offset] == '\n') ++line;
            ++offset;
        }
        offset += pos.index;
        return offset;
    }

    void GoToMatch(TextEditor& editor, const std::string& content, size_t found, size_t matchLen)
    {
        g_lastMatchOffset = found;
        int startLine = OffsetToLine(content, found);
        int startCol  = OffsetToColumn(content, found);
        int endLine   = OffsetToLine(content, found + matchLen);
        int endCol    = OffsetToColumn(content, found + matchLen);
        // Frame 1: move cursor to column 0 to reset horizontal scroll
        editor.SetCursor(TextEditor::DocPos(startLine, 0));
        editor.ScrollToLine(startLine, TextEditor::Scroll::alignMiddle);
        // Frame 2: select the match (deferred so scroll reset takes effect first)
        g_pendingMatch = PendingMatch{startLine, startCol, endLine, endCol};
    }

    // Search starting AFTER the last match (advances to next occurrence)
    void SearchNext(TextEditor& editor, const std::string& content, const char* text, bool caseSensitive, bool matchWord)
    {
        if (text[0] == '\0') return;
        std::string needle(text);
        size_t offset = (g_lastMatchOffset != std::string::npos) ? g_lastMatchOffset + 1 : CursorToOffset(editor, content);
        size_t found = FindInString(content, needle, offset, caseSensitive, matchWord);
        if (found == std::string::npos)
            found = FindInString(content, needle, 0, caseSensitive, matchWord);  // Wrap around
        if (found != std::string::npos)
            GoToMatch(editor, content, found, needle.size());
    }

    void SearchPrev(TextEditor& editor, const std::string& content, const char* text, bool caseSensitive, bool matchWord)
    {
        if (text[0] == '\0') return;
        std::string needle(text);
        // Search backward from before the last match
        size_t offset = (g_lastMatchOffset != std::string::npos && g_lastMatchOffset > 0) ? g_lastMatchOffset - 1 : CursorToOffset(editor, content);
        size_t found = RFindInString(content, needle, offset + 1, caseSensitive, matchWord);
        if (found == std::string::npos)
            found = RFindInString(content, needle, content.size(), caseSensitive, matchWord);  // Wrap around
        if (found != std::string::npos)
            GoToMatch(editor, content, found, needle.size());
    }

    // Count all matches and determine which one the cursor is on (1-based). Returns {current, total}.
    std::pair<int, int> CountMatches(const std::string& content, const char* text, bool caseSensitive, bool matchWord, size_t cursorOffset)
    {
        if (text[0] == '\0') return {0, 0};
        std::string needle(text);
        int total = 0;
        int current = 0;
        size_t pos = 0;
        while (true)
        {
            size_t found = FindInString(content, needle, pos, caseSensitive, matchWord);
            if (found == std::string::npos) break;
            ++total;
            if (found < cursorOffset)
                current = total;
            else if (current == 0)
                current = total;  // Cursor is before or at first match
            pos = found + 1;
        }
        return {current, total};
    }

    // The outline of a demo: its IMGUI_DEMO_MARKER labels ("Widgets/Basic/Button") as a tree, in the file's order. A
    // node's line is its marker's, or its first child's when it has none
    struct OutlineNode
    {
        std::string name, path;  // "Button", "Widgets/Basic/Button"
        int line = -1;           // 1-based
        std::vector<OutlineNode> children;
        bool hasMarker = false;  // its own marker, at `line` (else `line` is its first child's)
        bool markerLive = false; // that marker runs (the demo comments some out: "// IMGUI_DEMO_MARKER("Widgets")")
    };

    OutlineNode BuildOutline(const std::string& source)
    {
        OutlineNode root;
        const std::string pattern = "IMGUI_DEMO_MARKER(\"";
        int lineNum = 1;
        size_t lineStart = 0;
        for (size_t found = source.find(pattern); found != std::string::npos; found = source.find(pattern, found + 1))
        {
            for (size_t i = lineStart; i < found; ++i)
                if (source[i] == '\n')
                    ++lineNum;
            lineStart = found;
            size_t nameStart = found + pattern.size(), nameEnd = source.find('"', nameStart);
            if (nameEnd == std::string::npos)
                break;
            std::string path = source.substr(nameStart, nameEnd - nameStart);
            OutlineNode* node = &root;
            for (size_t start = 0; start <= path.size();)
            {
                size_t slash = path.find('/', start);
                size_t end = slash == std::string::npos ? path.size() : slash;
                std::string name = path.substr(start, end - start);
                auto child = std::find_if(node->children.begin(), node->children.end(),
                                          [&](const OutlineNode& c) { return c.name == name; });
                if (child == node->children.end())
                    child = node->children.insert(node->children.end(),
                                                  OutlineNode{name, path.substr(0, end), lineNum, {}});
                node = &*child;
                start = end + 1;
            }
            if (!node->hasMarker)
            {
                size_t lineBegin = source.rfind('\n', found);
                lineBegin = lineBegin == std::string::npos ? 0 : lineBegin + 1;
                node->hasMarker = true;
                node->markerLive = source.substr(lineBegin, found - lineBegin).find("//") == std::string::npos;
                node->line = lineNum;
            }
        }
        return root;
    }

    // -----------------------------------------------------------------------------------------------------------------
    // Reveal a section in the demo window (spike): open the tree nodes above its marker, then scroll to it.
    // The nodes' labels come from the demo's source: the tree call just above each level's marker. Dear ImGui keeps a
    // node's open state in its window's storage, under the hash of its label and of the ID stack: a TreeNode pushes its
    // ID for its children, a CollapsingHeader does not.
    // -----------------------------------------------------------------------------------------------------------------
    std::vector<std::string> SplitLines(const std::string& content);
    const OutlineNode& OutlineOf(const std::string& content);

    struct TreeCall
    {
        std::string label;      // empty: none
        bool pushesId = false;  // TreeNode, TreeNodeEx; not CollapsingHeader
        bool opens = true;      // false: a PushID("label") (it changes the ID of what follows, opens nothing)
        bool tabBar = false;    // a BeginTabBar: the tab after it is selected there
        bool tab = false;       // a BeginTabItem
    };

    TreeCall TreeCallOn(const std::string& line)
    {
        for (const char* fn : {"CollapsingHeader(\"", "TreeNodeEx(\"", "TreeNode(\""})
        {
            size_t pos = line.find(fn);
            if (pos == std::string::npos)
                continue;
            size_t start = pos + strlen(fn), end = line.find('"', start);
            if (end != std::string::npos)
                return {line.substr(start, end - start), fn[0] == 'T'};
        }
        return {};
    }

    std::string Lowered(std::string s)
    {
        std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) { return (char)std::tolower(c); });
        return s;
    }

    // The first tree call whose label starts with `part` (ignoring case): a header, or a node; its line index, or -1
    int FindTreeCall(const std::vector<std::string>& lines, const std::string& part, bool header, TreeCall& call)
    {
        std::string wanted = Lowered(part);
        for (size_t i = 0; i < lines.size(); ++i)
        {
            TreeCall c = TreeCallOn(lines[i]);
            if (!c.label.empty() && c.pushesId != header && Lowered(c.label).rfind(wanted, 0) == 0)
            {
                call = c;
                return (int)i;
            }
        }
        return -1;
    }

    // A PushID("...") just after a header, before its first node: it enters the IDs of its nodes (e.g. "Tables")
    TreeCall PushIdAfter(const std::vector<std::string>& lines, int headerLine)
    {
        for (int i = headerLine + 1; i < (int)lines.size() && i <= headerLine + 12; ++i)
        {
            if (!TreeCallOn(lines[(size_t)i]).label.empty())
                break;
            size_t pos = lines[(size_t)i].find("PushID(\"");
            size_t end = pos == std::string::npos ? pos : lines[(size_t)i].find('"', pos + 8);
            if (end != std::string::npos)
                return {lines[(size_t)i].substr(pos + 8, end - pos - 8), true, false};
        }
        return {};
    }

    // The tree calls to open for a section, from the top level down; empty when a level is not found. The marker
    // paths do not always follow the tree: the top level is always a header, possibly with a node of its name inside
    // (the marker "Configuration" is in TreeNode("Configuration##2"), in the header "Configuration")
    std::vector<TreeCall> RevealChain(const std::vector<std::string>& lines, const OutlineNode& root,
                                      const std::string& path)
    {
        std::vector<TreeCall> chain;
        const OutlineNode* node = &root;
        size_t nodeIndent = std::string::npos;  // of the last node's call
        for (size_t start = 0, level = 0; start <= path.size(); ++level)
        {
            size_t slash = path.find('/', start);
            std::string part = path.substr(start, (slash == std::string::npos ? path.size() : slash) - start);
            start = slash == std::string::npos ? path.size() + 1 : slash + 1;
            bool last = start > path.size();
            auto child = std::find_if(node->children.begin(), node->children.end(),
                                      [&](const OutlineNode& c) { return c.name == part; });
            if (child == node->children.end())
                return {};
            node = &*child;
            TreeCall call;
            int callLine = -1;
            if (node->hasMarker)  // the call just above its marker
                for (int i = node->line - 1; i >= 0 && i >= node->line - 5 && callLine < 0; --i)
                    if (!(call = TreeCallOn(lines[(size_t)i])).label.empty())
                        callLine = i;
            // or on the line after it: the marker, then `if (!ImGui::TreeNode("..."))` (ImGuiKit's demo, a few of
            // Dear ImGui's)
            if (node->hasMarker && callLine < 0 && node->line < (int)lines.size()  // (line: 1-based)
                && !(call = TreeCallOn(lines[(size_t)node->line])).label.empty())
                callLine = node->line;
            if (callLine < 0 && !(last && node->hasMarker))  // no marker: by its name
                callLine = FindTreeCall(lines, part, level == 0, call);
            if (callLine < 0)
            {
                if (last && node->hasMarker)
                    break;  // a leaf: a widget inside its parent's node (e.g. "Widgets/Basic/Button")
                return {};
            }
            if (level == 0)
            {
                int headerLine = callLine;
                if (call.pushesId)  // a node: the header of the same name holds it
                {
                    TreeCall header;
                    headerLine = FindTreeCall(lines, part, true, header);
                    if (headerLine < 0)
                        return {};
                    chain.push_back(header);
                }
                else
                    chain.push_back(call);
                TreeCall push = PushIdAfter(lines, headerLine);
                if (!push.label.empty())
                    chain.push_back(push);
                if (!call.pushesId)
                    continue;
            }
            // A call not indented under the last node's is beside it, not inside (the marker "Configuration/Backend
            // Flags" is in the header "Configuration", beside the node "Configuration##2")
            size_t indent = lines[(size_t)callLine].find_first_not_of(' ');
            if (nodeIndent != std::string::npos && indent <= nodeIndent)
                chain.pop_back();
            chain.push_back(call);
            nodeIndent = indent;
        }
        return chain;
    }

    std::string g_revealTarget;  // the section whose marker scrolls the demo window to it, when it runs
    std::string g_menuWindowToPlace;  // a window of the demo's menus, just opened: over the demo's pane, once it exists
    int g_menuWindowFrame = 0;        // the frame it was opened at
    int g_revealScrolls = 0;     // at as many frames: the first scroll may be clamped to the content of before (a tab)
    double g_revealTime = -10.;  // when the last reveal started: "Show demo" flashes
    std::map<std::string, int> g_sectionInViewFrame;  // per section: the last frame when its zone was in view
    int g_demoShownFrame = -1;                        // the last frame when the explorer showed the demo

    // "Show demo" blinks when the reader settles on a section that the demo does not show
    struct ShowDemoBlink
    {
        std::string path;   // the section, and whether the demo shows it: the state that settles
        bool inView = false;
        double since = 0.;  // when that state started
    };
    ShowDemoBlink g_showDemoBlink;

    // The string literal after `call` on a line (e.g. the label of `DemoHeader("`), or empty
    std::string LiteralAfter(const std::string& line, const char* call)
    {
        size_t pos = line.find(call);
        if (pos == std::string::npos)
            return {};
        size_t start = pos + strlen(call), end = line.find('"', start);
        return end == std::string::npos ? std::string() : line.substr(start, end - start);
    }

    // The outline's node of a section, or null
    const OutlineNode* FindOutlineNode(const OutlineNode& root, const std::string& path)
    {
        const OutlineNode* node = &root;
        for (size_t start = 0; start <= path.size();)
        {
            size_t end = std::min(path.find('/', start), path.size());
            std::string part = path.substr(start, end - start);
            auto child = std::find_if(node->children.begin(), node->children.end(),
                                      [&](const OutlineNode& c) { return c.name == part; });
            if (child == node->children.end())
                return nullptr;
            node = &*child;
            start = end + 1;
        }
        return node;
    }

    // The plot demos (ImPlot, ImPlot3D) have a function per demo, which DemoHeader("label", function) calls in a
    // tree node, in a tab. The calls to open for a section come from the function around its marker: the tab bar, the
    // tab, the node (none for a function called alone in its tab: the config). Empty when a level is not found
    std::vector<TreeCall> TabRevealChain(const std::vector<std::string>& lines, const OutlineNode& root,
                                         const std::string& path)
    {
        const OutlineNode* node = FindOutlineNode(root, path);
        if (node == nullptr || !node->hasMarker)
            return {};
        std::string function;  // from its definition: "void Demo_LinePlots() {"
        for (int i = node->line - 1; i >= 0 && function.empty(); --i)
            if (lines[(size_t)i].rfind("void ", 0) == 0 && lines[(size_t)i].find('(') != std::string::npos)
                function = lines[(size_t)i].substr(5, lines[(size_t)i].find('(') - 5);
        int callLine = -1;
        std::string header;
        for (int i = 0; i < (int)lines.size() && callLine < 0 && !function.empty(); ++i)
        {
            const std::string& line = lines[(size_t)i];
            if (line.find(", " + function + ")") != std::string::npos)
                header = LiteralAfter(line, "DemoHeader(\"");
            if (!header.empty() || line.find(" " + function + "();") != std::string::npos)
                callLine = i;
        }
        std::string tab, tabBar;
        int tabLine = callLine;
        for (; tabLine >= 0 && tab.empty(); --tabLine)
            tab = LiteralAfter(lines[(size_t)tabLine], "BeginTabItem(\"");
        for (int i = tabLine; i >= 0 && tabBar.empty(); --i)
            tabBar = LiteralAfter(lines[(size_t)i], "BeginTabBar(\"");
        if (tab.empty() || tabBar.empty())
            return {};
        // BeginTabBar and BeginTabItem push their IDs, for what they hold
        std::vector<TreeCall> chain = {{tabBar, true, false, true, false}, {tab, true, false, false, true}};
        if (!header.empty())
            chain.push_back({header, true, true});
        return chain;
    }

    // The calls to open for a section: in the Dear ImGui demo, ImGuiKit's and ImGuiTouch's (built the same way), its
    // nested tree nodes; in the plot demos, a tab and a node. Empty when not found
    std::vector<TreeCall> SectionChain(const std::vector<std::string>& lines, const OutlineNode& root,
                                       const std::string& path)
    {
        const std::string& library = GetCurrentLibrary().name;
        bool imgui_like = library == "ImGui" || library == "ImGuiKit" || library == "ImGuiTouch";
        return imgui_like ? RevealChain(lines, root, path) : TabRevealChain(lines, root, path);
    }

    // The window of the current library's demo, or null (no reveal there)
    ImGuiWindow* DemoWindow()
    {
        const std::string& name = GetCurrentLibrary().demoWindowName;
        return name.empty() ? nullptr : ImGui::FindWindowByName(name.c_str());
    }

    // Opens the nodes of a section in the demo window, and selects its tab; its marker, when it runs, scrolls there.
    // False when the demo window or a level is not found
    bool RevealInDemo(const std::vector<std::string>& lines, const OutlineNode& root, const std::string& path)
    {
        // A section of Dear ImGui's demo menus (Examples, Tools): its window opens, as its menu item does, over the
        // demo's pane (it would open at its own place, beyond a phone's screen)
        const char* menuWindow = GetCurrentLibrary().name == "ImGui"
                                     ? ShowDemoWindow_MenuSectionWindow(path.c_str(), true) : nullptr;
        if (menuWindow != nullptr)
        {
            g_menuWindowToPlace = menuWindow;
            g_menuWindowFrame = ImGui::GetFrameCount();
            g_revealTarget = path;
            g_revealScrolls = 3;
            g_revealTime = ImGui::GetTime();
            return true;
        }
        ImGuiWindow* demo = DemoWindow();
        std::vector<TreeCall> chain = SectionChain(lines, root, path);
        if (demo == nullptr || chain.empty())
            return false;
        ImGuiID seed = demo->ID;
        ImGuiTabBar* tabBar = nullptr;
        for (const TreeCall& call : chain)
        {
            ImGuiID id = ImHashStr(call.label.c_str(), 0, seed);
            if (call.tabBar && (tabBar = ImGui::GetCurrentContext()->TabBars.GetByKey(id)) == nullptr)
                return false;  // never shown
            if (call.tab && tabBar != nullptr)
                tabBar->NextSelectedTabId = id;
            if (call.opens)
                demo->StateStorage.SetInt(id, 1);
            if (call.pushesId)
                seed = id;
        }
        g_revealTarget = path;
        g_revealScrolls = 3;
        g_revealTime = ImGui::GetTime();
        return true;
    }

    // The spike's measurement: reveals each live marker of the demo in turn (the demo window's storage cleared
    // before each), and counts those whose marker ran within 15 frames. Started by "?reveal_selftest" in the page's
    // URL, or the environment variable IMGUI_EXPLORER_REVEAL_SELFTEST; the result goes to stdout
    struct RevealSelfTest
    {
        bool started = false, active = false, fired = false;
        std::vector<std::string> paths, missed, notFound;
        size_t index = 0;
        int frames = 0, ok = 0;
    };
    RevealSelfTest g_revealSelfTest;

    void CollectLivePaths(const OutlineNode& node, std::vector<std::string>& paths)
    {
        for (const OutlineNode& child : node.children)
        {
            if (child.markerLive)
                paths.push_back(child.path);
            CollectLivePaths(child, paths);
        }
    }

    void RevealSelfTestStep(const std::string& cppContent)
    {
        RevealSelfTest& t = g_revealSelfTest;
        if (!t.started)
        {
#ifdef __EMSCRIPTEN__
            bool asked = EM_ASM_INT({ return location.search.indexOf('reveal_selftest') >= 0 ? 1 : 0; }) != 0;
#else
            bool asked = std::getenv("IMGUI_EXPLORER_REVEAL_SELFTEST") != nullptr;
#endif
            if (!asked || cppContent.empty() || DemoWindow() == nullptr)
                return;
            t.started = t.active = true;
            CollectLivePaths(OutlineOf(cppContent), t.paths);
            printf("reveal self-test: %zu live markers\n", t.paths.size());
        }
        if (!t.active)
            return;
        if (t.index >= t.paths.size())
        {
            printf("reveal self-test: %d / %zu revealed; %zu not found; %zu found but their marker did not run\n",
                   t.ok, t.paths.size(), t.notFound.size(), t.missed.size());
            for (const std::string& p : t.notFound)
                printf("  not found: %s\n", p.c_str());
            for (const std::string& p : t.missed)
                printf("  did not run: %s\n", p.c_str());
            t.active = false;
            return;
        }
        const std::string& path = t.paths[t.index];
        if (t.frames == 0)
        {
            DemoWindow()->StateStorage.Clear();
            t.fired = false;
            if (!RevealInDemo(SplitLines(cppContent), OutlineOf(cppContent), path))
            {
                t.notFound.push_back(path);
                ++t.index;
                return;
            }
        }
        if (t.fired)
            ++t.ok;
        else if (t.frames < 15)
        {
            ++t.frames;
            return;
        }
        else
            t.missed.push_back(path);
        g_revealTarget.clear();
        t.frames = 0;
        ++t.index;
    }

    // The outline's nodes as a tree. A click on a name selects its section; on a section with children, it also
    // unfolds it (the small arrow is hard to reach, on a phone above all). When the popup appears, the current section
    // is unfolded, selected and scrolled to
    void ShowOutlineNodes(const OutlineNode& node, const OutlineNode*& clicked, const std::string& current,
                          bool appearing)
    {
        for (const OutlineNode& child : node.children)
        {
            ImGuiTreeNodeFlags flags = ImGuiTreeNodeFlags_SpanAvailWidth;
            if (child.children.empty())
                flags |= ImGuiTreeNodeFlags_Leaf | ImGuiTreeNodeFlags_NoTreePushOnOpen;
            bool isCurrent = child.path == current;
            if (isCurrent)
                flags |= ImGuiTreeNodeFlags_Selected;
            if (appearing && current.rfind(child.path + "/", 0) == 0)
                ImGui::SetNextItemOpen(true);
            bool open = ImGui::TreeNodeEx(child.path.c_str(), flags, "%s", child.name.c_str());
            if (appearing && isCurrent)
                ImGui::SetScrollHereY(0.3f);
            bool toggled = ImGui::IsItemToggledOpen();
            if ((ImGui::IsItemClicked() && !toggled) || (toggled && open))  // a leaf, or a section that unfolds
                clicked = &child;
            if (open && !child.children.empty())
            {
                ShowOutlineNodes(child, clicked, current, appearing);
                ImGui::TreePop();
            }
        }
    }

    // The outline of a file's content, built at its first display (the content does not change once loaded)
    const OutlineNode& OutlineOf(const std::string& content)
    {
        static std::map<const std::string*, std::pair<size_t, OutlineNode>> cache;
        auto& entry = cache[&content];
        if (entry.first != content.size())
            entry = {content.size(), BuildOutline(content)};
        return entry.second;
    }

    // The section of a line (1-based): the one whose marker is the nearest above (a line after a nested section, still
    // in its parent, goes to the nested one). Null before the first marker
    void FindSectionAt(const OutlineNode& node, int line, const OutlineNode*& best)
    {
        for (const OutlineNode& child : node.children)
        {
            if (child.hasMarker && child.line <= line && (best == nullptr || child.line > best->line))
                best = &child;
            FindSectionAt(child, line, best);
        }
    }

    // A section's path for the eye: "Widgets > Basic > Button", its first segments folded ("... > Button") when it is
    // wider than maxWidth
    std::string SectionCrumb(const std::string& path, float maxWidth)
    {
        std::vector<std::string> parts;
        for (size_t start = 0; start <= path.size();)
        {
            size_t slash = path.find('/', start);
            size_t end = slash == std::string::npos ? path.size() : slash;
            parts.push_back(path.substr(start, end - start));
            start = end + 1;
        }
        for (size_t first = 0; first < parts.size(); ++first)
        {
            std::string crumb = first > 0 ? "..." : "";
            for (size_t i = first; i < parts.size(); ++i)
                crumb += (crumb.empty() ? "" : " " ICON_FA_ANGLE_RIGHT " ") + parts[i];
            if (ImGui::CalcTextSize(crumb.c_str()).x <= maxWidth || first + 1 == parts.size())
                return crumb;
        }
        return path;
    }

    // The outline's sections whose path holds every word of the search (lower case, separated by spaces), in order
    void FindOutlineMatches(const OutlineNode& node, const std::string& search,
                            std::vector<const OutlineNode*>& matches)
    {
        for (const OutlineNode& child : node.children)
        {
            std::string path = Lowered(child.path);
            bool all = true;
            for (size_t start = 0; start < search.size() && all;)
            {
                size_t end = search.find(' ', start);
                end = end == std::string::npos ? search.size() : end;
                all = end == start || path.find(search.substr(start, end - start)) != std::string::npos;
                start = end + 1;
            }
            if (all)
                matches.push_back(&child);
            FindOutlineMatches(child, search, matches);
        }
    }

    std::map<std::string, int> g_editorReadingLine;  // per file and language: a quarter down the visible code
    TextEditor* g_shownEditor = nullptr;  // the editor drawn at the last frame (none on the API tab)

    // The section of the cursor's line when it is on screen (the reader clicked there), else of the reading line. Null
    // before the first section
    const OutlineNode* SectionShown(TextEditor& editor, const OutlineNode& outline, const std::string& displayName)
    {
        const OutlineNode* section = nullptr;
        TextEditor::DocPos cursor = editor.GetMainCursorPosition();  // on screen at the previous frame
        int line = editor.IsDocPosVisible(cursor) ? (int)cursor.line + 1 : g_editorReadingLine[displayName];
        FindSectionAt(outline, line, section);
        return section;
    }
    bool g_showDemoRequested = false;            // a narrow layout then shows the demo pane

    // Shows a section in the demo window (with the C++ demo's labels: the demo window runs the C++ demo), and asks a
    // narrow layout to show the demo pane
    void ShowSectionInDemo(const CodeFile& cf, const std::string& path)
    {
        if (cf.cppState == LoadState::Loaded)
            RevealInDemo(SplitLines(cf.cppContent), OutlineOf(cf.cppContent), path);
        g_showDemoRequested = true;
    }

    // Whether "Show demo" can open a section: its calls are found in the demo's source (checked once per section)
    bool CanRevealInDemo(const CodeFile& cf, const std::string& path)
    {
        if (GetCurrentLibrary().demoWindowName.empty())
            return false;
        if (GetCurrentLibrary().name == "ImGui" && ShowDemoWindow_MenuSectionWindow(path.c_str(), false) != nullptr)
            return true;  // a window of the demo's menus
        static std::map<const std::string*, std::vector<std::string>> lines;  // per demo source
        static std::map<std::pair<const std::string*, std::string>, bool> known;
        auto key = std::make_pair(&cf.cppContent, path);
        auto found = known.find(key);
        if (found != known.end())
            return found->second;
        std::vector<std::string>& sourceLines = lines[&cf.cppContent];
        if (sourceLines.empty())
            sourceLines = SplitLines(cf.cppContent);
        return known[key] = !SectionChain(sourceLines, OutlineOf(cf.cppContent), path).empty();
    }

    // Links to a section, in the standalone explorer only (DemoCodeViewer_EnableLinks): ?lib=implot&demo=<section>.
    // The bundle's explorer shows the manuals in place, and has its own routes in the address bar
    bool g_linksEnabled = false;
    std::string g_sectionRequest;    // the section a link opens: its path, or words of it (as in the search)
    int g_sectionRequestFrames = 0;  // frames spent waiting for the demo window, whose tab bars appear as it runs
    std::string g_addressBarQuery;   // the query last written to the address bar

    std::string UrlEncoded(const std::string& s)
    {
        std::string r;
        for (unsigned char c : s)
        {
            if (isalnum(c) || c == '-' || c == '_' || c == '.' || c == '~')
                r += (char)c;
            else
            {
                char hex[4];
                snprintf(hex, sizeof(hex), "%%%02X", c);
                r += hex;
            }
        }
        return r;
    }

    // "?lib=implot&demo=Plots%2FLine%20Plots"; without a section, the library alone. "&lang=python" when the code
    // shows Python
    std::string SectionQuery(const std::string& path)
    {
        std::string lib = Lowered(GetCurrentLibrary().name);
        return "?lib=" + lib + (path.empty() ? "" : "&demo=" + UrlEncoded(path))
               + (g_userPrefPython ? "&lang=python" : "");
    }

    // A link to a section: on the web, at the page's own address (a local server, a preview)
    std::string SectionLink(const std::string& path)
    {
#ifdef __EMSCRIPTEN__
        char* base = (char*)EM_ASM_PTR({
            var s = window.location.origin + window.location.pathname;
            var n = lengthBytesUTF8(s) + 1;
            var buf = _malloc(n);
            stringToUTF8(s, buf, n);
            return buf;
        });
        std::string link = std::string(base) + SectionQuery(path);
        free(base);
        return link;
#else
        return "https://pthom.github.io/imgui_explorer/" + SectionQuery(path);
#endif
    }

    // Opens the section a link asked for, once the demo's code is loaded: the code scrolls to it, the demo window
    // opens it (retried for a while: the window and its tab bars exist only after its first frames), a phone shows
    // the demo pane
    void SectionRequestStep(CodeFile& cf, const DemoFileInfo& file)
    {
        if (g_sectionRequest.empty() || cf.cppState != LoadState::Loaded)
            return;
        const OutlineNode& outline = OutlineOf(cf.cppContent);
        const OutlineNode* node = FindOutlineNode(outline, g_sectionRequest);
        if (node == nullptr)
        {
            std::vector<const OutlineNode*> matches;
            FindOutlineMatches(outline, Lowered(g_sectionRequest), matches);
            node = matches.empty() ? nullptr : matches.front();
        }
        if (node == nullptr)
        {
            g_sectionRequest.clear();
            return;
        }
        if (g_sectionRequestFrames == 0)
        {
            g_pendingScrollFile = file.cppDisplayName();
            g_pendingScrollLine = node->line;
            g_pendingScrollSection = node->path;  // in Python, the code shows the same section
            g_pendingScrollPython = false;
            g_showDemoRequested = true;
        }
        bool revealed = RevealInDemo(SplitLines(cf.cppContent), outline, node->path);
        if (revealed || ++g_sectionRequestFrames > 120)
            g_sectionRequest.clear();
    }

    // The section the code shows, or will show (a link, a search, a tap in the demo): on a phone, the code pane is not
    // drawn until a tap on "Code", and its reading section stays empty
    const std::string& CurrentSection(const CodeFile& cf)
    {
        return !g_pendingScrollSection.empty() ? g_pendingScrollSection : cf.readingSection;
    }

    // On the web, the address bar follows the section the code shows: copying it shares that section
    // (replaceState: no entry in the history)
    void AddressBarStep(const CodeFile& cf)
    {
#ifdef __EMSCRIPTEN__
        if (!g_linksEnabled || !g_sectionRequest.empty())
            return;
        std::string query = SectionQuery(CurrentSection(cf));
        if (query == g_addressBarQuery)
            return;
        g_addressBarQuery = query;
        EM_ASM({
            window.history.replaceState(null, "", window.location.pathname + UTF8ToString($0) + window.location.hash);
        }, query.c_str());
#else
        (void)cf;
#endif
    }

    // The outline's popup, opened by OpenPopup("##outline") in the same ID scope: a search of the demo's sections, or
    // their tree, unfolded at the current one. A click shows the section in the code (at its next display) and in the
    // demo window. Returns the clicked section, or null
    const OutlineNode* OutlinePopup(CodeFile& cf, const DemoFileInfo& file, bool python, const std::string& current,
                                    float minWidth = 0.f)
    {
        ImVec2 screen = ImGui::GetMainViewport()->WorkSize;  // a phone: within the screen
        ImGui::SetNextWindowSizeConstraints(ImVec2(ImMax(ImGui::GetFontSize() * 14.f, minWidth), 0.f),
                                            ImVec2(screen.x, screen.y * 0.7f));
        // Opaque: it opens over the search field, whose placeholder showed behind the query
        ImVec4 popupBg = ImGui::GetStyleColorVec4(ImGuiCol_PopupBg);
        popupBg.w = 1.f;
        ImGui::PushStyleColor(ImGuiCol_PopupBg, popupBg);
        bool open = ImGui::BeginPopup("##outline");  // the background is drawn here
        ImGui::PopStyleColor();
        if (!open)
            return nullptr;
        const OutlineNode& outline = OutlineOf(python ? cf.pyContent : cf.cppContent);
        // The search: the sections whose path holds every word (ignoring case), as a list; Enter takes the
        // first. It has the keyboard at once, except on a touch screen (the phone's keyboard would cover the tree)
        static char search[128] = "";
        bool appearing = ImGui::IsWindowAppearing();
        if (appearing)
        {
            search[0] = '\0';
            if (!(ImGui::GetIO().ConfigFlags & ImGuiConfigFlags_IsTouchScreen))
                ImGui::SetKeyboardFocusHere();
        }
        ImGui::SetNextItemWidth(-FLT_MIN);
        bool enter = ImGui::InputTextWithHint("##outline_search", ICON_FA_SEARCH " Search the demos", search,
                                              sizeof(search), ImGuiInputTextFlags_EnterReturnsTrue);
        const OutlineNode* clicked = nullptr;
        // The tree, or the matches, in a child: its scroll to the current section keeps the search in view
        const ImGuiStyle& popupStyle = ImGui::GetStyle();
        float listHeight = screen.y * 0.7f - ImGui::GetFrameHeightWithSpacing() - 2.f * popupStyle.WindowPadding.y;
        ImGui::SetNextWindowSizeConstraints(ImVec2(0.f, 0.f), ImVec2(FLT_MAX, listHeight));
        ImGui::BeginChild("##outline_list", ImVec2(0.f, 0.f),
                          ImGuiChildFlags_AutoResizeX | ImGuiChildFlags_AutoResizeY);
        if (search[0] != '\0')
        {
            std::vector<const OutlineNode*> matches;
            FindOutlineMatches(outline, Lowered(search), matches);
            for (const OutlineNode* m : matches)
                if (ImGui::Selectable((SectionCrumb(m->path, FLT_MAX) + "##" + m->path).c_str()))
                    clicked = m;
            if (enter && !matches.empty())
                clicked = matches.front();
            if (matches.empty())
                ImGui::TextDisabled("No section matches");
        }
        else
            ShowOutlineNodes(outline, clicked, current, appearing);
        ImGui::EndChild();
        if (clicked != nullptr)
        {
            g_pendingScrollFile = file.cppDisplayName();
            g_pendingScrollLine = clicked->line;
            g_pendingScrollSection = clicked->path;  // in C++, the Python code shows the same section
            g_pendingScrollPython = python;
            if (cf.cppState == LoadState::Loaded)  // the demo window runs the C++ demo: its labels
                RevealInDemo(SplitLines(cf.cppContent), OutlineOf(cf.cppContent), clicked->path);
            if (clicked->children.empty() || search[0] != '\0')  // a section that unfolds keeps the tree open
                ImGui::CloseCurrentPopup();
        }
        // Within the screen (a phone): Dear ImGui places a popup when it appears, before the list's width is known
        const ImGuiViewport* viewport = ImGui::GetMainViewport();
        ImVec2 popupPos = ImGui::GetWindowPos(), popupSize = ImGui::GetWindowSize();
        ImVec2 maxPos(viewport->WorkPos.x + viewport->WorkSize.x - popupSize.x,
                      viewport->WorkPos.y + viewport->WorkSize.y - popupSize.y);
        ImVec2 inside(ImMax(viewport->WorkPos.x, ImMin(popupPos.x, maxPos.x)),
                      ImMax(viewport->WorkPos.y, ImMin(popupPos.y, maxPos.y)));
        if (inside.x != popupPos.x || inside.y != popupPos.y)
            ImGui::SetWindowPos(inside);
        ImGui::EndPopup();
        return clicked;
    }

    // Parse IMGUI_DEMO_MARKER("section") calls from source text, return section → 1-based line map
    std::map<std::string, int> ParseMarkers(const std::string& source)
    {
        std::map<std::string, int> markers;
        const std::string pattern = "IMGUI_DEMO_MARKER(\"";
        int lineNum = 1;
        size_t searchFrom = 0;

        while (true)
        {
            size_t found = source.find(pattern, searchFrom);
            if (found == std::string::npos) break;

            // Count newlines only between the last position and this match (one linear pass total)
            for (size_t i = searchFrom; i < found; ++i)
                if (source[i] == '\n') ++lineNum;

            // Extract marker name up to the closing quote on the same line
            size_t nameStart = found + pattern.size();
            size_t nameEnd   = source.find('"', nameStart);
            size_t lineEnd   = source.find('\n', found);
            if (nameEnd != std::string::npos && (lineEnd == std::string::npos || nameEnd < lineEnd))
                markers[source.substr(nameStart, nameEnd - nameStart)] = lineNum;

            // Advance past this line
            searchFrom = (lineEnd != std::string::npos) ? lineEnd + 1 : source.size();
            if (lineEnd != std::string::npos) ++lineNum;
        }
        return markers;
    }

    // Scrolls an editor to a line at its top, when it is next drawn; a narrow layout then also scrolls it sideways
    void ScrollLineToTop(TextEditor& editor, int topLine)
    {
        editor.ScrollToLine(topLine, TextEditor::Scroll::alignTop);
        g_pendingDedents[&editor] = {topLine, false};
    }

    // The indentation (in columns) that the lines from `first` share, over `count` lines; blank lines do not count
    int CommonIndent(const TextEditor& editor, int first, int count)
    {
        int indent = -1;
        for (int line = ImMax(first, 0); line < first + count && line < (int)editor.GetLineCount(); ++line)
        {
            std::string text = editor.GetLineText((size_t)line);
            size_t spaces = text.find_first_not_of(' ');
            if (spaces != std::string::npos)
                indent = indent < 0 ? (int)spaces : ImMin(indent, (int)spaces);
        }
        return ImMax(indent, 0);
    }

    // Shows a line: the cursor on it, scrolled near the top, highlighted by a line marker (not a selection: a selection
    // would feed the copy button and the search)
    void MarkLine(TextEditor& editor, int line)
    {
        editor.AddMarker((size_t)line, IM_COL32(255, 220, 100, 110), IM_COL32(255, 220, 100, 36), "", "");
        editor.SetCursor(TextEditor::DocPos(line, 0));
        ScrollLineToTop(editor, line - 2);
    }
    // The same in one language (the other loses its marker)
    void ShowLine(CodeFile& cf, bool python, int line)
    {
        cf.cppEditor.ClearMarkers();
        cf.pyEditor.ClearMarkers();
        MarkLine(python ? cf.pyEditor : cf.cppEditor, line);
    }

    void PopulateEditor(CodeFile& cf, const std::string& content, bool isPython)
    {
        TextEditor& editor = isPython ? cf.pyEditor : cf.cppEditor;
        editor.SetText(content);
        editor.SetLanguage(isPython
            ? TextEditor::LookupLanguage("Python")
            : TextEditor::LookupLanguage("C++"));
        editor.SetReadOnlyEnabled(true);
        editor.SetShowLineNumbersEnabled(true);
        editor.SetShowWhitespacesEnabled(false);
        editor.SetLineFoldingEnabled(true);
        editor.SetSmoothScrollingEnabled(true);  // the jumps (outline, demo, declarations) glide there, fast
        if (isPython) {
            cf.pyContent = content;
            cf.pyMarkers = ParseMarkers(content);
            cf.pyState   = LoadState::Loaded;
        } else {
            cf.cppContent = content;
            cf.cppState   = LoadState::Loaded;
        }
    }

    // Resolve the file path for a Python file, using pyPackageRelativePath if
    // in Python-only mode and the field is set, otherwise flat lookup in demo code dir.
    std::string ResolvePyFilePath(const DemoFileInfo& fileInfo)
    {
        if (g_pythonOnlyMode && !fileInfo.pyPackageRelativePath.empty())
            return g_pythonPackageRoot + "/" + fileInfo.pyPackageRelativePath;
        std::string dir = GetDemoCodeDir();
        if (!dir.empty())
            return dir + "/" + fileInfo.pyDisplayName();
        return {};
    }

    // Desktop: reads from demo code dir via std::ifstream.
    // Emscripten: called from OnWgetLoad after emscripten_async_wget completes.
    void LoadFile(const DemoFileInfo& fileInfo)
    {
        CodeFile& cf = g_codeFiles[fileInfo.baseName];

#ifndef __EMSCRIPTEN__
        auto loadOne = [&](const std::string& path, LoadState& state, bool isPython)
        {
            if (state != LoadState::NotLoaded) return;
            state = LoadState::Loading;

            if (!path.empty()) {
                std::ifstream f(path);
                if (f) {
                    std::string content(std::istreambuf_iterator<char>(f), {});
                    PopulateEditor(cf, content, isPython);
                    return;
                }
            }
            state = LoadState::Failed;
        };

        {
            std::string dir = GetDemoCodeDir();
            std::string cppPath = dir.empty() ? "" : dir + "/" + fileInfo.cppDisplayName();
            loadOne(cppPath, cf.cppState, false);
        }
        if (fileInfo.hasPython)
            loadOne(ResolvePyFilePath(fileInfo), cf.pyState, true);
#endif
    }

#ifdef __EMSCRIPTEN__
    // Pending fetch map: MEMFS path ("/demo_code/foo.cpp") → {baseName, isPython}
    struct PendingFetch { std::string baseName; bool isPython; };
    std::map<std::string, PendingFetch> g_pendingFetches;

    void OnWgetDone(const char* arg, bool success)
    {
        // arg is the MEMFS local path ("/demo_code/foo.cpp") for onload,
        // or possibly the URL ("demo_code/foo.cpp") for onerror — try both.
        std::string key(arg);
        auto it = g_pendingFetches.find(key);
        if (it == g_pendingFetches.end())
            it = g_pendingFetches.find("/" + key);
        if (it == g_pendingFetches.end()) return;

        auto [baseName, isPython] = it->second;
        g_pendingFetches.erase(it);
        CodeFile& cf = g_codeFiles[baseName];
        LoadState& state = isPython ? cf.pyState : cf.cppState;

        if (!success) { state = LoadState::Failed; return; }

        // File is in MEMFS — ensure path has leading slash
        std::string path = (arg[0] == '/') ? key : ("/" + key);
        std::ifstream f(path);
        if (f) {
            std::string content(std::istreambuf_iterator<char>(f), {});
            PopulateEditor(cf, content, isPython);
        } else {
            state = LoadState::Failed;
        }
    }

    void OnWgetLoad (const char* path) { OnWgetDone(path, true);  }
    void OnWgetError(const char* path) { OnWgetDone(path, false); }

    void RequestFileLoad(const DemoFileInfo& fileInfo)
    {
        // Create /demo_code/ dir in MEMFS once (wget does not create parent dirs).
        static bool dirCreated = false;
        if (!dirCreated) { mkdir("/demo_code", 0777); dirCreated = true; }

        CodeFile& cf = g_codeFiles[fileInfo.baseName];
        auto fetchOne = [&](const std::string& url, LoadState& state, bool isPython)
        {
            if (state != LoadState::NotLoaded) return;
            state = LoadState::Loading;
            std::string localPath = "/" + url;
            g_pendingFetches[localPath] = {fileInfo.baseName, isPython};
            emscripten_async_wget(url.c_str(), localPath.c_str(), OnWgetLoad, OnWgetError);
        };
        fetchOne(fileInfo.cppFetchUrl(), cf.cppState, false);
        if (fileInfo.hasPython)
            fetchOne(fileInfo.pyFetchUrl(), cf.pyState, true);
    }
#endif  // __EMSCRIPTEN__

    int FindFileIndexInCurrentLibrary(const char* displayName)
    {
        // Match against .cpp display names in current library
        auto files = GetCurrentLibraryFiles();
        for (size_t i = 0; i < files.size(); ++i)
        {
            if (files[i].cppDisplayName() == displayName)
                return (int)i;
        }
        return -1;
    }

    void SearchInApi(const std::string& searchTerm)
    {
        // Find the API reference file that contains the search term
        auto files = GetCurrentLibraryFiles();
        int apiIdx = -1;
        int firstApiIdx = -1;
        for (size_t i = 0; i < files.size(); ++i)
        {
            if (!files[i].isApiReference) continue;
            if (firstApiIdx < 0) firstApiIdx = (int)i;

            // Check if this API file's content contains the term
            auto it = g_codeFiles.find(files[i].baseName);
            if (it != g_codeFiles.end() && !it->second.cppContent.empty())
            {
                if (it->second.cppContent.find(searchTerm) != std::string::npos)
                {
                    apiIdx = (int)i;
                    break;
                }
            }
            else
            {
                // File not loaded yet — load it now to check
#ifndef __EMSCRIPTEN__
                LoadFile(files[i]);
                auto it2 = g_codeFiles.find(files[i].baseName);
                if (it2 != g_codeFiles.end() && it2->second.cppContent.find(searchTerm) != std::string::npos)
                {
                    apiIdx = (int)i;
                    break;
                }
#endif
            }
        }
        // Fall back to first API file if term not found in any
        if (apiIdx < 0) apiIdx = firstApiIdx;
        if (apiIdx < 0) return;

        // Switch to API tab
        g_currentFileIndex = apiIdx;

        // Fill search buffer and trigger search
        snprintf(g_searchBuffer, sizeof(g_searchBuffer), "%s", searchTerm.c_str());
        g_searchBarOpen = true;
        g_lastMatchOffset = std::string::npos;  // Reset to search from beginning
        g_pendingApiTabIndex = apiIdx;
        g_pendingApiSearch = true;
    }


    // -----------------------------------------------------------------------------------------------------------------
    // The API tab: the card of an entry of the index (api_index.h), the list of all the entries, a filter
    // -----------------------------------------------------------------------------------------------------------------

    std::string IdentifierAtCursor(const TextEditor& editor)
    {
        auto pos = editor.GetMainCursorPosition();
        return ApiIndex_IdentifierAt(editor.GetLineText(pos.line), pos.index);
    }

    std::string BareCppName(const std::string& cppName)
    {
        size_t pos = cppName.rfind("::");
        return pos == std::string::npos ? cppName : cppName.substr(pos + 2);
    }

    // The first declarations file of the library, in the shown language: "imgui.h", or "imgui.pyi"
    std::string FirstApiFileName(bool python)
    {
        for (const auto& file : GetCurrentLibraryFiles())
            if (file.isApiReference)
                return python ? file.pyDisplayName() : file.cppDisplayName();
        return "the declarations";
    }

    // The declarations file where an entry is looked up, in the shown language: its header's, or the library's first
    // when the explorer does not have that header (imgui_stdlib.h), as "Go to declaration" does
    std::string ApiFileName(const std::string& header, bool python)
    {
        for (const auto& file : GetCurrentLibraryFiles())
            if (file.isApiReference && file.cppDisplayName() == header)
                return python ? file.pyDisplayName() : file.cppDisplayName();
        return FirstApiFileName(python);
    }

    // The name of an entry in a list: without the module in Python (button, ImDrawList.add_line), as typed in C++
    std::string ListLabel(const ApiRef& ref, bool python)
    {
        if (!python)
            return ref.CppName();
        return ref.owner ? ref.owner->name + "." + ref.entry->name : ref.entry->name;
    }

    // The card to show: the entry, revealed in the tree, and a step of the history (the forward steps dropped)
    void SelectEntry(const ApiRef& ref)
    {
        g_apiCurrent = ref;
        g_apiRevealPending = true;
        if (g_apiHistoryPos >= 0 && g_apiHistory[g_apiHistoryPos] == ref)
            return;
        g_apiHistory.resize(g_apiHistoryPos + 1);
        g_apiHistory.push_back(ref);
        g_apiHistoryPos = (int)g_apiHistory.size() - 1;
    }

    // Back or forward in the history (step: -1 or +1)
    void StepHistory(int step)
    {
        int pos = g_apiHistoryPos + step;
        if (pos < 0 || pos >= (int)g_apiHistory.size())
            return;
        g_apiHistoryPos = pos;
        g_apiCurrent = g_apiHistory[pos];
        g_apiCandidates.clear();
        g_apiFilter[0] = '\0';
        g_apiRevealPending = true;
    }

    // Shows the hits of a lookup in the API tab: the entry when there is one, a choice otherwise
    void OpenApi(const std::vector<ApiRef>& hits)
    {
        if (hits.empty())
            return;
        if (hits.size() == 1)
        {
            SelectEntry(hits[0]);
            g_apiCandidates.clear();
        }
        else
        {
            g_apiCurrent = ApiRef();
            g_apiCandidates = hits;
        }
        g_apiFilter[0] = '\0';
        g_currentFileIndex = (int)GetCurrentLibraryFiles().size();
        g_pendingApiTabSelect = true;
    }

    // A signature wrapped at the card's width: a break after a comma, the continuation indented (the snippet's editor
    // does not wrap)
    std::string WrapSignature(const std::string& text, size_t maxChars)
    {
        std::string out, line;
        std::vector<std::string> lines;
        for (size_t pos = 0; pos < text.size(); ++pos)
        {
            char c = text[pos];
            if (c == '\n')
            {
                lines.push_back(line);
                line.clear();
                continue;
            }
            line += c;
            if (c == ',' && pos + 1 < text.size() && text[pos + 1] == ' ' && line.size() >= maxChars - 20)
            {
                // the rest of the signature, if it does not fit, continues on an indented line
                size_t end = text.find('\n', pos);
                size_t restLen = (end == std::string::npos ? text.size() : end) - pos;
                if (restLen > maxChars - line.size())
                {
                    lines.push_back(line);
                    line = "    ";
                    ++pos;  // the space after the comma
                }
            }
        }
        lines.push_back(line);
        for (size_t i = 0; i < lines.size(); ++i)
            out += (i ? "\n" : "") + lines[i];
        return out;
    }

    std::vector<ApiRef> HitsAt(const std::string& line, size_t column);
    void ShowApiTooltip(const ApiRef& ref, bool python, size_t hitCount);

    // In a toolbar: the next item goes on the same line, or on the next one when it does not fit (a narrow screen)
    void SameLineIfFits(float itemWidth, float spacing = -1.f)
    {
        ImGui::SameLine(0.f, spacing);
        if (ImGui::GetContentRegionAvail().x < itemWidth)
            ImGui::NewLine();
    }

    float CheckboxWidth(const char* label)
    {
        const ImGuiStyle& style = ImGui::GetStyle();
        return ImGui::GetFrameHeight() + style.ItemInnerSpacing.x + ImGui::CalcTextSize(label, nullptr, true).x;
    }

    float ButtonWidth(const char* label)
    {
        return ImGui::CalcTextSize(label, nullptr, true).x + 2.f * ImGui::GetStyle().FramePadding.x;
    }

    // The text, cut at its end with "..." to fit a width
    std::string ElidedToWidth(const std::string& text, float maxWidth)
    {
        if (ImGui::CalcTextSize(text.c_str()).x <= maxWidth)
            return text;
        std::string cut = text;
        while (!cut.empty() && ImGui::CalcTextSize((cut + "...").c_str()).x > maxWidth)
            cut.pop_back();
        return cut + "...";
    }

    // A block of code with syntax highlighting, selectable and copyable (rich_md's snippets), not capped in height;
    // the snippet shows a wrap button when a line overflows
    void ShowSnippet(const std::string& code, bool python)
    {
        Snippets::SnippetData data;
        data.Code = code;
        data.Language = python ? Snippets::SnippetLanguage::Python : Snippets::SnippetLanguage::Cpp;
        data.ShowCursorPosition = false;
        data.MaxHeightInLines = 0;
        data.DeIndentCode = false;
        // The API of the identifier under the mouse, as in the code editors: a tooltip, and "API: ..." on a right-click
        data.OnHover = [python](const std::string& line, size_t column)
        {
            if (!g_apiTooltips)
                return false;
            auto hits = HitsAt(line, column);
            if (hits.empty())
                return false;
            ImGui::BeginTooltip();
            ShowApiTooltip(hits[0], python, hits.size());
            ImGui::EndTooltip();
            return true;
        };
        data.OnContextMenu = [python](const std::string& line, size_t column)
        {
            auto hits = HitsAt(line, column);
            if (hits.empty())
                return false;
            std::string name = python ? hits[0].PyName() : hits[0].CppName();
            if (ImGui::MenuItem((std::string(ICON_FA_BOOK " API: ") + name + (hits.size() > 1 ? " ..." : "")).c_str()))
                OpenApi(hits);
            return true;
        };
        Snippets::ShowCodeSnippet(data);
    }

    // The characters that fit on a line of code at the current width
    size_t CodeCharsPerLine()
    {
        auto codeFont = RichMd::GetCodeFont();
        if (codeFont.font)
            ImGui::PushFont(codeFont.font, codeFont.size);
        float glyph = ImGui::CalcTextSize("M").x;
        if (codeFont.font)
            ImGui::PopFont();
        float width = ImGui::GetContentRegionAvail().x - ImGui::GetFontSize() * 6.f;  // the line numbers, the copy button
        return glyph > 0.f ? (size_t)(width / glyph) : 80;
    }

    // The entries for the identifier at a column of a line of code, for a hover or a menu: a bare name is not an
    // attribute ("size", "flags" or "min_x" in the code name a variable, not a struct's field)
    std::vector<ApiRef> HitsAt(const std::string& line, size_t column)
    {
        std::string identifier = ApiIndex_IdentifierAt(line, column);
        if (identifier.empty())
            return {};
        std::vector<ApiRef> hits = ApiIndex_Lookup(GetCurrentLibrary().apiModules, identifier);
        bool qualified = identifier.find('.') != std::string::npos || identifier.find("::") != std::string::npos;
        if (!qualified)
            hits.erase(std::remove_if(hits.begin(), hits.end(),
                                      [](const ApiRef& r) { return r.entry->kind == "attribute"; }), hits.end());
        return hits;
    }

    // A header outside the library's core (imgui_stdlib.h): where it comes from, in an accent color (both themes)
    void ShowHeaderNote(const ApiEntry& e)
    {
        if (e.headerNote.empty())
            return;
        ImVec4 color = IsLightTheme() ? ImVec4(0.70f, 0.35f, 0.f, 1.f) : ImVec4(1.f, 0.70f, 0.30f, 1.f);
        ImGui::PushStyleColor(ImGuiCol_Text, color);
        ImGui::TextWrapped(ICON_FA_INFO_CIRCLE " %s", e.headerNote.c_str());
        ImGui::PopStyleColor();
    }

    // The hover tooltip: the signature in the shown language, in Python the C++ name, the first sentence of the doc
    // A signature in a tooltip, as the card shows it: highlighted, wrapped after its commas (a tooltip cannot scroll).
    // As wide as its longest line: a snippet otherwise takes the available width, which a tooltip takes from it
    void ShowTooltipSignature(const std::string& signature, bool python, float maxWidth)
    {
        auto codeFont = RichMd::GetCodeFont();
        if (codeFont.font)
            ImGui::PushFont(codeFont.font, codeFont.size);
        float glyph = ImGui::CalcTextSize("M").x;
        if (codeFont.font)
            ImGui::PopFont();
        std::string code = WrapSignature(signature, (size_t)(maxWidth / glyph));
        size_t longest = 0;
        for (size_t start = 0; start <= code.size();)
        {
            size_t end = code.find('\n', start);
            end = end == std::string::npos ? code.size() : end;
            longest = std::max(longest, end - start);
            start = end + 1;
        }
        Snippets::SnippetData data;
        data.Code = code;
        data.Language = python ? Snippets::SnippetLanguage::Python : Snippets::SnippetLanguage::Cpp;
        data.ShowCopyButton = false;
        data.ShowCursorPosition = false;
        data.MaxHeightInLines = 0;
        data.DeIndentCode = false;
        Snippets::ShowCodeSnippet(data, (float)(longest + 8) * glyph);  // the snippet's margins: 7 glyphs, and one
    }

    void ShowApiTooltip(const ApiRef& ref, bool python, size_t hitCount)
    {
        const ApiEntry& e = *ref.entry;
        float wrap = ImGui::GetFontSize() * 45.f;
        std::string signature = python ? e.py : e.cpp;
        if (!e.typedefCpp.empty())  // an enum: the type of its values in the API, as on its card
            signature = python ? e.typedefPy : e.cpp + "\n" + e.typedefCpp;
        ShowTooltipSignature(signature.empty() ? (python ? ref.PyName() : ref.CppName()) : signature, python, wrap);
        ImGui::PushTextWrapPos(ImGui::GetCursorPosX() + wrap);
        if (python)
            ImGui::TextDisabled("C++: %s", ref.CppName().c_str());
        ShowHeaderNote(ref.owner ? *ref.owner : e);
        std::string sentence = ApiIndex_FirstSentence(e.doc.empty() ? e.note : e.doc);
        if (!sentence.empty())
            ImGui::TextUnformatted(sentence.c_str());
        if (hitCount > 1)
            ImGui::TextDisabled("%zu entries have this name: the API button lists them", hitCount);
        ImGui::PopTextWrapPos();
    }

    struct DemoUse
    {
        int line;             // 1-based
        std::string section;  // the IMGUI_DEMO_MARKER section above it
        std::string text;     // the line, trimmed
    };

    // The lines of a demo file that use an entry (a call for a function, the name for the others), each with the demo
    // section it belongs to. Comment lines are skipped
    std::vector<DemoUse> FindDemoUses(const std::string& content, const ApiRef& ref, bool python)
    {
        auto isIdent = [](char c) { return std::isalnum((unsigned char)c) || c == '_'; };
        std::string name = python ? ref.entry->name : BareCppName(ref.CppName());
        bool isCall = ref.entry->kind == "function" || ref.entry->kind == "method";
        const std::string markerPattern = "IMGUI_DEMO_MARKER(\"";
        std::vector<DemoUse> uses;
        std::string section;
        int lineNum = 1;
        size_t pos = 0;
        while (pos < content.size() && uses.size() < 60)
        {
            size_t eol = content.find('\n', pos);
            if (eol == std::string::npos)
                eol = content.size();
            std::string line = content.substr(pos, eol - pos);
            pos = eol + 1;
            size_t first = line.find_first_not_of(" \t");
            std::string trimmed = first == std::string::npos ? "" : line.substr(first);
            int thisLine = lineNum++;
            if (trimmed.empty() || trimmed.rfind("//", 0) == 0 || trimmed.rfind("#", 0) == 0)
                continue;
            size_t m = line.find(markerPattern);
            if (m != std::string::npos)
            {
                size_t s = m + markerPattern.size();
                size_t e = line.find('"', s);
                if (e != std::string::npos)
                    section = line.substr(s, e - s);
                continue;
            }
            size_t f = 0;
            while ((f = line.find(name, f)) != std::string::npos)
            {
                size_t after = f + name.size();
                bool wordStart = f == 0 || !isIdent(line[f - 1]);
                bool wordEnd = after >= line.size() || !isIdent(line[after]);
                if (wordStart && wordEnd)
                {
                    bool ok = true;
                    if (isCall)
                    {
                        size_t k = after;
                        while (k < line.size() && line[k] == ' ')
                            ++k;
                        ok = k < line.size() && line[k] == '(';
                    }
                    if (ok)
                    {
                        uses.push_back({thisLine, section, trimmed});
                        break;
                    }
                }
                f = after;
            }
        }
        return uses;
    }

    // "In the demo": a framed block with the lines of the library's demo file that use the entry, counted; a click
    // scrolls the code there
    void ShowDemoUses(const ApiRef& ref, bool python)
    {
        auto files = GetCurrentLibraryFiles();
        int demoIndex = -1;
        for (size_t i = 0; i < files.size(); ++i)
            if (!files[i].isApiReference && (!python || files[i].hasPython))
            {
                demoIndex = (int)i;
                break;
            }
        if (demoIndex < 0)
            return;
        const DemoFileInfo& file = files[demoIndex];
#ifdef __EMSCRIPTEN__
        RequestFileLoad(file);
#else
        LoadFile(file);
#endif
        CodeFile& cf = g_codeFiles[file.baseName];
        const std::string& content = python ? cf.pyContent : cf.cppContent;
        std::string displayName = python ? file.pyDisplayName() : file.cppDisplayName();

        // The uses, found once per entry, file and language
        static const ApiEntry* cachedEntry = nullptr;
        static std::string cachedFile;
        static std::vector<DemoUse> cachedUses;
        if (!content.empty() && (cachedEntry != ref.entry || cachedFile != displayName))
        {
            cachedEntry = ref.entry;
            cachedFile = displayName;
            cachedUses = FindDemoUses(content, ref, python);
        }

        ImGui::Dummy(ImVec2(0.f, ImGui::GetFontSize() * 0.8f));
        ImGui::PushStyleColor(ImGuiCol_ChildBg, ImVec4(0.5f, 0.5f, 0.5f, 0.10f));
        ImGui::BeginChild("api_uses", ImVec2(0.f, 0.f),
                          ImGuiChildFlags_Borders | ImGuiChildFlags_AutoResizeY | ImGuiChildFlags_AlwaysUseWindowPadding);
        std::string name = python ? ref.PyName() : ref.CppName();
        if (content.empty())
            ImGui::TextDisabled(ICON_FA_SPINNER " In the demo: loading %s ...", displayName.c_str());
        else if (cachedUses.empty())
            ImGui::TextDisabled("In the demo: %s is not used in %s", name.c_str(), displayName.c_str());
        else
        {
            ImGui::Text("In the demo: %zu use%s of %s", cachedUses.size(), cachedUses.size() > 1 ? "s" : "", name.c_str());
            std::string howTo = "(" + displayName + ", a click shows the line)";
            SameLineIfFits(ImGui::CalcTextSize(howTo.c_str()).x);
            ImGui::TextDisabled("%s", howTo.c_str());
            ImGui::Spacing();
            auto codeFont = RichMd::GetCodeFont();
            for (size_t i = 0; i < cachedUses.size() && i < 40; ++i)
            {
                const DemoUse& use = cachedUses[i];
                std::string label = (use.section.empty() ? std::string("(top of file)") : use.section)
                                    + "  line " + std::to_string(use.line) + "##use" + std::to_string(i);
                if (ImGui::Selectable(label.c_str()))
                {
                    g_pendingScrollFile = file.cppDisplayName();
                    g_pendingScrollLine = use.line;
                    g_pendingScrollSection.clear();
                    g_pendingScrollPython = python;
                    g_currentFileIndex = demoIndex;
                }
                ImGui::Indent();
                if (codeFont.font)
                    ImGui::PushFont(codeFont.font, codeFont.size * 0.9f);
                ImGui::TextDisabled("%s", use.text.substr(0, 110).c_str());
                if (codeFont.font)
                    ImGui::PopFont();
                ImGui::Unindent();
            }
            if (cachedUses.size() > 40)
                ImGui::TextDisabled("... and %zu more", cachedUses.size() - 40);
        }
        ImGui::EndChild();
        ImGui::PopStyleColor();
    }

    // -----------------------------------------------------------------------------------------------------------------
    // "Go to declaration": the line of an entry in the header (C++) or in the stub (Python)
    // -----------------------------------------------------------------------------------------------------------------

    std::vector<std::string> SplitLines(const std::string& content)
    {
        std::vector<std::string> lines;
        size_t pos = 0;
        while (pos <= content.size())
        {
            size_t eol = content.find('\n', pos);
            if (eol == std::string::npos)
                eol = content.size();
            lines.push_back(content.substr(pos, eol - pos));
            pos = eol + 1;
        }
        return lines;
    }

    std::string NormalizeSpaces(const std::string& text)
    {
        std::string out;
        bool pendingSpace = false;
        for (char c : text)
        {
            if (std::isspace((unsigned char)c))
            {
                pendingSpace = true;
                continue;
            }
            if (pendingSpace && !out.empty())
                out += ' ';
            pendingSpace = false;
            out += c;
        }
        return out;
    }

    bool IsWordAt(const std::string& line, size_t pos, size_t len)
    {
        auto ident = [](char c) { return std::isalnum((unsigned char)c) || c == '_'; };
        bool start = pos == 0 || !ident(line[pos - 1]);
        bool end = pos + len >= line.size() || !ident(line[pos + len]);
        return start && end;
    }

    std::string Trimmed(const std::string& line)
    {
        size_t first = line.find_first_not_of(" \t");
        return first == std::string::npos ? "" : line.substr(first);
    }

    // The 1-based line of a declaration in a header: a function by its signature (spaces collapsed), else by a
    // call-like "Name("; a struct or an enum by its head ("struct Name", not a forward declaration "struct Name;");
    // a member or an attribute by its name, inside its owner. -1 when not found
    int FindCppDeclaration(const std::vector<std::string>& lines, const ApiRef& ref)
    {
        const ApiEntry& e = *ref.entry;
        std::string bare = BareCppName(ref.CppName());
        size_t from = 0;
        if (ref.owner)
        {
            int ownerLine = FindCppDeclaration(lines, ApiRef{ref.module, ref.owner, nullptr});
            if (ownerLine > 0)
                from = (size_t)ownerLine;
        }
        if (e.kind == "function" || e.kind == "method")
        {
            std::string signature = NormalizeSpaces(e.cpp.substr(0, e.cpp.find('\n')));
            if (!signature.empty())
                for (size_t i = from; i < lines.size(); ++i)
                    if (NormalizeSpaces(lines[i]).find(signature) != std::string::npos)
                        return (int)i + 1;
            for (size_t i = from; i < lines.size(); ++i)
            {
                // The code only: comments name other entries ("struct ImGuiInputTextCallbackData; // ... InputText()")
                const std::string line = lines[i].substr(0, lines[i].find("//"));
                size_t pos = 0;
                while ((pos = line.find(bare, pos)) != std::string::npos)
                {
                    size_t k = pos + bare.size();
                    while (k < line.size() && line[k] == ' ')
                        ++k;
                    if (IsWordAt(line, pos, bare.size()) && k < line.size() && line[k] == '(')
                        return (int)i + 1;
                    pos += bare.size();
                }
            }
        }
        else if (e.kind == "typedef")
        {
            for (size_t i = from; i < lines.size(); ++i)
            {
                std::string trimmed = Trimmed(lines[i]);
                if (trimmed.rfind("typedef ", 0) != 0)
                    continue;
                size_t pos = 0;
                while ((pos = trimmed.find(bare, pos)) != std::string::npos)
                {
                    if (IsWordAt(trimmed, pos, bare.size()))
                        return (int)i + 1;
                    pos += bare.size();
                }
            }
        }
        else if (e.kind == "class" || e.kind == "enum")
        {
            for (size_t i = from; i < lines.size(); ++i)
            {
                std::string trimmed = Trimmed(lines[i]);
                for (const char* prefix : {"struct ", "class ", "enum class ", "enum "})
                {
                    std::string head = std::string(prefix) + bare;
                    if (trimmed.rfind(head, 0) != 0 || !IsWordAt(trimmed, strlen(prefix), bare.size()))
                        continue;
                    std::string rest = Trimmed(trimmed.substr(head.size()));
                    if (rest.empty() || rest[0] != ';')  // not a forward declaration
                        return (int)i + 1;
                }
            }
        }
        else
        {
            for (size_t i = from; i < lines.size(); ++i)
            {
                // The code only: comments name other entries ("struct ImGuiInputTextCallbackData; // ... InputText()")
                const std::string line = lines[i].substr(0, lines[i].find("//"));
                size_t pos = 0;
                while ((pos = line.find(bare, pos)) != std::string::npos)
                {
                    if (IsWordAt(line, pos, bare.size()))
                        return (int)i + 1;
                    pos += bare.size();
                }
            }
        }
        return -1;
    }

    // The 1-based line of a declaration in a stub: "def name(" or "class Name" at the top level, or inside the owner's
    // class for a method, an attribute ("name:") or a member ("name ="). -1 when not found
    int FindPyDeclaration(const std::vector<std::string>& lines, const ApiRef& ref)
    {
        const ApiEntry& e = *ref.entry;
        bool nested = ref.owner != nullptr;
        size_t from = 0;
        if (nested)
        {
            int ownerLine = FindPyDeclaration(lines, ApiRef{ref.module, ref.owner, nullptr});
            if (ownerLine > 0)
                from = (size_t)ownerLine;
        }
        for (size_t i = from; i < lines.size(); ++i)
        {
            const std::string& line = lines[i];
            size_t indent = line.find_first_not_of(' ');
            if (indent == std::string::npos || line[indent] == '#')
                continue;
            if (nested && indent == 0)
                break;  // the owner's block ended
            if (!nested && indent != 0)
                continue;
            std::string trimmed = line.substr(indent);
            bool found = false;
            if (e.kind == "function" || e.kind == "method")
                found = trimmed.rfind("def " + e.name + "(", 0) == 0;
            else if (e.kind == "class" || e.kind == "enum")
                found = trimmed.rfind("class " + e.name, 0) == 0 && IsWordAt(trimmed, 6, e.name.size());
            else
                found = trimmed.rfind(e.name + ":", 0) == 0 || trimmed.rfind(e.name + " =", 0) == 0
                        || trimmed.rfind(e.name + " :", 0) == 0;
            if (found)
                return (int)i + 1;
        }
        return -1;
    }

    // Shows the declaration of an entry in the header's tab (C++) or the stub's (Python). Returns false when the
    // file is not loaded yet: the request waits (the web loads the files asynchronously)
    bool GoToDeclaration(const ApiRef& ref, bool python)
    {
        const ApiEntry& located = ref.owner ? *ref.owner : *ref.entry;
        auto files = GetCurrentLibraryFiles();
        int index = -1;
        for (size_t i = 0; i < files.size(); ++i)
            if (files[i].isApiReference && files[i].cppDisplayName() == located.header)
                index = (int)i;
        if (index < 0)
            for (size_t i = 0; i < files.size() && index < 0; ++i)
                if (files[i].isApiReference)
                    index = (int)i;
        if (index < 0)
            return true;
        const DemoFileInfo& file = files[index];
        if (python && !file.hasPython)
            python = false;
#ifdef __EMSCRIPTEN__
        RequestFileLoad(file);
#else
        LoadFile(file);
#endif
        CodeFile& cf = g_codeFiles[file.baseName];
        LoadState state = python ? cf.pyState : cf.cppState;
        if (state == LoadState::NotLoaded || state == LoadState::Loading)
            return false;
        const std::string& content = python ? cf.pyContent : cf.cppContent;
        if (content.empty())
            return true;
        auto lines = SplitLines(content);
        int line = python ? FindPyDeclaration(lines, ref) : FindCppDeclaration(lines, ref);
        if (line < 0)
        {
            SearchInApi(python ? ref.entry->name : BareCppName(ref.CppName()));  // the text search, as a fallback
            return true;
        }
        g_pendingScrollFile = file.cppDisplayName();
        g_pendingScrollLine = line;
        g_pendingScrollSection.clear();
        g_pendingScrollPython = python;
        g_currentFileIndex = index;
        return true;
    }

    void RequestGoToDeclaration(const ApiRef& ref, bool python)
    {
        g_pendingDeclRef = GoToDeclaration(ref, python) ? ApiRef() : ref;
        g_pendingDeclPython = python;
    }

    void ResolvePendingDeclaration()
    {
        if (g_pendingDeclRef.entry != nullptr && GoToDeclaration(g_pendingDeclRef, g_pendingDeclPython))
            g_pendingDeclRef = ApiRef();
    }

    // The intro of the section an entry belongs to (carried by the section's first entry), or of its part when the
    // entry sits directly under the part
    std::string SectionText(const ApiModule& module, const ApiEntry& entry)
    {
        std::string text, partText;
        for (const auto& e : module.entries)
        {
            if (!e.partText.empty())
                partText = e.partText;
            if (!e.sectionText.empty())
                text = e.sectionText;
            if (&e == &entry)
                return e.section.empty() ? partText : text;
            if (e.section != entry.section)
                text.clear();
            if (e.part != entry.part)
                partText.clear();
        }
        return "";
    }

    // The card of an entry: its names, its signatures in both languages, its doc, its members, the links to its pages.
    // `ref` is a copy: a click inside the card (a type, a member, a snippet's menu) changes g_apiCurrent while the
    // card is still drawing
    void ShowApiCard(ApiRef ref, bool python)
    {
        const ApiEntry& e = *ref.entry;
        float em = ImGui::GetFontSize();

        // The title: the name in the shown language, the kind; in Python, the C++ name under it (a C++ reader needs no
        // Python name)
        ImGui::PushFont(nullptr, em * 1.35f);
        ImGui::TextUnformatted(python ? ref.PyName().c_str() : ref.CppName().c_str());
        ImGui::PopFont();
        ImGui::SameLine();
        ImGui::TextDisabled("%s", e.kind.c_str());
        if (python)
            ImGui::TextDisabled("C++: %s", ref.CppName().c_str());
        ShowHeaderNote(ref.owner ? *ref.owner : e);

        // Where it is declared: the owner, the header, the section
        const ApiEntry& located = ref.owner ? *ref.owner : e;
        if (ref.owner)
        {
            ImGui::TextDisabled("Member of");
            ImGui::SameLine();
            if (ImGui::SmallButton(ListLabel(ApiRef{ref.module, ref.owner, nullptr}, python).c_str()))
            {
                SelectEntry(ApiRef{ref.module, ref.owner, nullptr});
                return;
            }
        }
        std::string where = located.header;
        const std::string& place = located.section.empty() ? located.part : located.section;
        if (!place.empty())
            where += (where.empty() ? "" : ", ") + place;
        if (!where.empty())
        {
            ImGui::TextDisabled("%s", where.c_str());
            std::string intro = SectionText(*ref.module, located);
            if (!intro.empty())
            {
                // The section's intro: a tooltip on hover, a popup on click (for touch screens)
                ImGui::SameLine();
                ImGui::PushStyleColor(ImGuiCol_Text, RichMd::LinkColor());
                if (ImGui::SmallButton(located.section.empty() ? ICON_FA_INFO_CIRCLE " about this part"
                                                               : ICON_FA_INFO_CIRCLE " about this section"))
                    ImGui::OpenPopup("section_intro");
                ImGui::PopStyleColor();
                if (ImGui::IsItemHovered(ImGuiHoveredFlags_DelayShort) && !ImGui::IsPopupOpen("section_intro"))
                {
                    ImGui::BeginTooltip();
                    ImGui::PushTextWrapPos(ImGui::GetFontSize() * 45.f);
                    ImGui::TextUnformatted(intro.c_str());
                    ImGui::PopTextWrapPos();
                    ImGui::EndTooltip();
                }
                if (ImGui::BeginPopup("section_intro"))
                {
                    ImGui::PushTextWrapPos(ImGui::GetFontSize() * 45.f);
                    ImGui::TextUnformatted(intro.c_str());
                    ImGui::PopTextWrapPos();
                    ImGui::EndPopup();
                }
            }
        }

        // Online doc (the module's page, its C++ view), find in the header or the stub (the text search), copy
        ImGui::AlignTextToFramePadding();
        ImGui::TextDisabled("Online doc:");
        std::string cppUrl = ref.CppUrl();
        auto pythonDocButton = [&]()
        {
            SameLineIfFits(ButtonWidth(ICON_FA4_EXTERNAL_LINK " Python"));
            bool clicked = ImGui::Button(ICON_FA4_EXTERNAL_LINK " Python");
            ImmApp::BrowseToUrlOnItemClick(clicked, ref.Url().c_str());
            ImGui::SetItemTooltip("%s", ref.Url().c_str());
        };
        auto cppDocButton = [&]()
        {
            if (cppUrl.empty())
                return;
            SameLineIfFits(ButtonWidth(ICON_FA4_EXTERNAL_LINK " C++"));
            bool clicked = ImGui::Button(ICON_FA4_EXTERNAL_LINK " C++");
            ImmApp::BrowseToUrlOnItemClick(clicked, cppUrl.c_str());
            ImGui::SetItemTooltip("%s", cppUrl.c_str());
        };
        if (python)  // the shown language first
        {
            pythonDocButton();
            cppDocButton();
        }
        else
        {
            cppDocButton();
            pythonDocButton();
        }
        SameLineIfFits(ButtonWidth("Go to declaration"), em * 1.5f);
        std::string apiFile = ApiFileName(located.header, python);
        if (ImGui::Button("Go to declaration"))
            RequestGoToDeclaration(ref, python);
        ImGui::SetItemTooltip("The line that declares it, in %s", apiFile.c_str());
        std::string findLabel = "Find in " + apiFile;
        SameLineIfFits(ButtonWidth(findLabel.c_str()));
        if (ImGui::Button(findLabel.c_str()))
            SearchInApi(python ? e.name : BareCppName(ref.CppName()));
        ImGui::SetItemTooltip("The text search in the declarations");
        std::string signature = python ? e.py : e.cpp;
        std::string cppSignature = e.cpp;
        if (!e.typedefCpp.empty())  // an enum: the type of its values in the API, under its declaration
        {
            cppSignature += "\n" + e.typedefCpp;
            signature = python ? e.typedefPy : cppSignature;
        }

        // The signatures, as code blocks (highlighted, selectable, with a copy button): in Python, the Python one,
        // then the C++ one (the C++ docs and snippets are what a Python user reads on the web); in C++, the C++ one
        // only
        ImGui::Separator();
        size_t maxChars = CodeCharsPerLine();
        if (!signature.empty())
            ShowSnippet(WrapSignature(signature, maxChars), python);
        if (python && !cppSignature.empty())
        {
            ImGui::TextDisabled("C++");
            ShowSnippet(WrapSignature(cppSignature, maxChars), false);
        }
        if (!e.value.empty())
            ImGui::Text("= %s", e.value.c_str());

        // The doc: the header's lines, as they are
        if (!e.doc.empty() || !e.note.empty())
        {
            ImGui::Spacing();
            ImGui::PushTextWrapPos(0.f);
            if (!e.doc.empty())
                ImGui::TextUnformatted(e.doc.c_str());
            if (!e.note.empty())
                ImGui::TextUnformatted(e.note.c_str());
            ImGui::PopTextWrapPos();
        }
        if (python && !e.bindingsNote.empty())
        {
            ImGui::Spacing();
            ImGui::PushTextWrapPos(0.f);
            ImGui::TextDisabled("%s", e.bindingsNote.c_str());
            ImGui::PopTextWrapPos();
        }

        // The attributes of a struct (or the values of an enum) as one block of code, their comments inline, as the
        // header reads; the methods as a list, since a method has a card worth opening
        if (!e.children.empty())
        {
            std::string block;
            std::vector<const ApiEntry*> methods;
            for (const ApiEntry& c : e.children)
            {
                if (c.kind == "method")
                {
                    methods.push_back(&c);
                    continue;
                }
                std::string line;
                if (python)
                    line = c.kind == "member" ? c.name + (c.value.empty() ? "" : " = " + c.value) : c.py;
                else
                    line = c.cpp.empty() ? c.name : c.cpp;
                std::string note = NormalizeSpaces(c.note);
                if (!note.empty())
                    line += "  " + std::string(python ? "# " : (note.rfind("//", 0) == 0 ? "" : "// ")) + note;
                block += line + "\n";
            }
            if (!block.empty())
            {
                ImGui::SeparatorText(e.kind == "enum" ? "Values" : "Members");
                ShowSnippet(block, python);
            }
            if (!methods.empty())
            {
                ImGui::SeparatorText("Methods");
                auto codeFont = RichMd::GetCodeFont();
                for (size_t i = 0; i < methods.size(); ++i)
                {
                    const ApiEntry& c = *methods[i];
                    std::string label = python ? c.name : (c.cppName.empty() ? c.name : BareCppName(c.cppName));
                    if (codeFont.font)
                        ImGui::PushFont(codeFont.font, codeFont.size);
                    bool clicked = ImGui::Selectable((label + "##method" + std::to_string(i)).c_str());
                    if (codeFont.font)
                        ImGui::PopFont();
                    if (clicked)
                    {
                        SelectEntry(ApiRef{ref.module, &c, &e});
                        return;
                    }
                    std::string hint = ApiIndex_FirstSentence(c.doc.empty() ? c.note : c.doc);
                    if (!hint.empty())
                    {
                        ImGui::SameLine();
                        ImGui::TextDisabled("%s", hint.c_str());
                    }
                }
            }
        }

        ShowDemoUses(ref, python);
    }

    // The entries matching the filter, in both languages (a substring, case insensitive)
    void ShowApiFilterResults(const std::vector<const ApiModule*>& modules, bool python)
    {
        std::string needle = g_apiFilter;
        std::transform(needle.begin(), needle.end(), needle.begin(), [](unsigned char c) { return std::tolower(c); });
        auto matches = [&](const std::string& text)
        {
            std::string lower = text;
            std::transform(lower.begin(), lower.end(), lower.begin(), [](unsigned char c) { return std::tolower(c); });
            return lower.find(needle) != std::string::npos;
        };
        // The entries whose name is the filter first, then the others that contain it
        std::vector<ApiRef> exact, partial;
        auto collect = [&](const ApiRef& ref)
        {
            if (partial.size() >= 200)
                return;
            std::string py = ref.PyName(), cpp = ref.CppName();
            if (!matches(py) && !matches(cpp))
                return;
            std::string name = ref.entry->name, bare = BareCppName(cpp);
            std::transform(name.begin(), name.end(), name.begin(), [](unsigned char c) { return std::tolower(c); });
            std::transform(bare.begin(), bare.end(), bare.begin(), [](unsigned char c) { return std::tolower(c); });
            (name == needle || bare == needle ? exact : partial).push_back(ref);
        };
        for (const ApiModule* m : modules)
            for (const auto& entry : m->entries)
            {
                collect(ApiRef{m, &entry, nullptr});
                for (const auto& child : entry.children)
                    collect(ApiRef{m, &child, &entry});
            }
        int shown = 0;
        for (const auto* hits : {&exact, &partial})
            for (const ApiRef& ref : *hits)
            {
                std::string label = ListLabel(ref, python) + "##hit" + std::to_string(shown++);
                if (ImGui::Selectable(label.c_str()))
                {
                    SelectEntry(ref);
                    g_apiCandidates.clear();
                    g_apiFilter[0] = '\0';
                }
                if (python)  // the C++ name, which Dear ImGui's docs use; a C++ reader needs no Python name
                {
                    ImGui::SameLine();
                    ImGui::TextDisabled("%s", ref.CppName().c_str());
                }
            }
        if (shown == 0)
            ImGui::TextDisabled("No entry matches");
        else if (partial.size() >= 200)
            ImGui::TextDisabled("(the first 200)");
    }

    // All the entries, under their parts and sections (the headers' own). The parts that precede the first part with
    // functions (the forward declarations, the basic types) come after the functions: a reader starts with the API.
    // The stubs' Python-only additions (no C++ name: IM_COL32, Vec2Protocol) go last in Python, and are hidden in C++
    void ShowApiBrowser(const std::vector<const ApiModule*>& modules, bool python)
    {
        for (const ApiModule* m : modules)
        {
            ImGui::PushID(m->module.c_str());  // two modules may share a part's name (implot and implot.internal)
            // The module's title: its name in Python, its first header in C++
            std::string title = m->module;
            if (!python)
                for (const auto& e : m->entries)
                    if (!e.header.empty())
                    {
                        title = e.header;
                        break;
                    }
            ImGui::SeparatorText(title.c_str());

            // The parts, and their entries
            struct Part { std::string title; std::vector<const ApiEntry*> entries; bool hasFunction = false; };
            std::vector<Part> parts;
            for (const auto& e : m->entries)
            {
                if (!python && e.cppName.empty())
                    continue;
                // By title: the Python additions come in several runs (the stub's start, the custom bindings at the
                // end of a header)
                auto part = std::find_if(parts.begin(), parts.end(), [&](const Part& p) { return p.title == e.part; });
                if (part == parts.end())
                    part = parts.insert(parts.end(), Part{e.part, {}, false});
                part->entries.push_back(&e);
                if (e.kind == "function")
                    part->hasFunction = true;
            }
            std::vector<const Part*> ordered, before, additions;
            bool functionsSeen = false;
            for (const Part& part : parts)
            {
                if (part.title.empty())
                    additions.push_back(&part);
                else if (functionsSeen || part.hasFunction)
                {
                    functionsSeen = true;
                    ordered.push_back(&part);
                }
                else
                    before.push_back(&part);
            }
            ordered.insert(ordered.end(), before.begin(), before.end());
            ordered.insert(ordered.end(), additions.begin(), additions.end());

            // The current entry (its owner for a member): revealed when it was selected outside the tree
            const ApiEntry* current = g_apiCurrent.owner ? g_apiCurrent.owner : g_apiCurrent.entry;
            bool reveal = g_apiRevealPending && current != nullptr;
            for (const Part* part : ordered)
            {
                std::string partTitle = part->title.empty() ? "Python additions" : part->title;
                bool partHasCurrent = reveal
                    && std::find(part->entries.begin(), part->entries.end(), current) != part->entries.end();
                if (partHasCurrent)
                    ImGui::SetNextItemOpen(true);
                if (!ImGui::TreeNodeEx(partTitle.c_str(), ImGuiTreeNodeFlags_SpanAvailWidth))
                    continue;
                if (!part->entries.empty() && !part->entries.front()->partText.empty())
                {
                    // The part's intro: the banner's lines under its mark
                    ImGui::PushTextWrapPos(0.f);
                    ImGui::TextDisabled("%s", part->entries.front()->partText.c_str());
                    ImGui::PopTextWrapPos();
                    ImGui::Spacing();
                }
                std::string section;
                bool sectionOpen = true;
                for (size_t i = 0; i < part->entries.size(); ++i)
                {
                    const ApiEntry& e = *part->entries[i];
                    if (e.section != section)
                    {
                        if (sectionOpen && !section.empty())
                            ImGui::TreePop();
                        section = e.section;
                        if (partHasCurrent && !section.empty())  // the section's entries are contiguous
                            for (size_t j = i; j < part->entries.size() && part->entries[j]->section == section; ++j)
                                if (part->entries[j] == current)
                                    ImGui::SetNextItemOpen(true);
                        sectionOpen = section.empty() || ImGui::TreeNodeEx(section.c_str(), ImGuiTreeNodeFlags_SpanAvailWidth);
                        if (sectionOpen && !section.empty() && !e.sectionText.empty())
                        {
                            // The section's intro: the header's comments under its title
                            ImGui::PushTextWrapPos(0.f);
                            ImGui::TextDisabled("%s", e.sectionText.c_str());
                            ImGui::PopTextWrapPos();
                            ImGui::Spacing();
                        }
                    }
                    if (!sectionOpen)
                        continue;
                    ApiRef ref{m, &e, nullptr};
                    std::string label = ListLabel(ref, python) + "##entry" + std::to_string(i);
                    bool isCurrent = &e == current;
                    if (ImGui::Selectable(label.c_str(), isCurrent))
                    {
                        SelectEntry(ref);
                        g_apiRevealPending = false;  // it is in view: the user clicked it
                        g_apiCandidates.clear();
                    }
                    if (isCurrent && reveal)
                        ImGui::SetScrollHereY(0.3f);
                    std::string hint = ApiIndex_FirstSentence(e.doc);
                    if (!hint.empty())
                    {
                        ImGui::SameLine();
                        ImGui::TextDisabled("%s", hint.c_str());
                    }
                }
                if (sectionOpen && !section.empty())
                    ImGui::TreePop();
                ImGui::TreePop();
            }
            ImGui::PopID();
        }
        g_apiRevealPending = false;
    }

    void ShowApiTab()
    {
        // The entry, the candidates and the filter belong to a library: a switch starts from the list (the first
        // display is not a switch: the entry may have been selected from the code)
        static int lastLibrary = GetCurrentLibraryIndex();
        if (GetCurrentLibraryIndex() != lastLibrary)
        {
            lastLibrary = GetCurrentLibraryIndex();
            g_apiCurrent = ApiRef();
            g_apiCandidates.clear();
            g_apiFilter[0] = '\0';
            g_apiHistory.clear();  // the entries belong to the library's modules
            g_apiHistoryPos = -1;
        }
        const std::vector<std::string>& moduleNames = GetCurrentLibrary().apiModules;
        ApiIndexState state = ApiIndex_Load(GetDemoCodeDir(), moduleNames);
        auto modules = ApiIndex_Modules(moduleNames);
        if (modules.empty())
        {
            if (state == ApiIndexState::Loading)
                ImGui::Text(ICON_FA_SPINNER " Loading the API index ...");
            else
            {
                ImGui::TextWrapped("The API index is not available here. The API pages are online:");
                RichMd::RenderTextAsLink("imgui-bundle.pages.dev/doc/api", "https://imgui-bundle.pages.dev/doc/api/");
            }
            return;
        }
        bool python = g_showPython;

        // The toolbar: back and forward in the cards read, the filter, the whole list, the pages
        float em = ImGui::GetFontSize();
        ImGui::BeginDisabled(g_apiHistoryPos <= 0);
        ImGui::SetNextItemShortcut(ImGuiMod_Alt | ImGuiKey_LeftArrow, ImGuiInputFlags_RouteGlobal);
        if (ImGui::SmallButton(ICON_FA_ARROW_LEFT "##back") || ImGui::IsMouseClicked(3))
            StepHistory(-1);
        ImGui::EndDisabled();
        if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled))
            ImGui::SetTooltip("Back (Alt+Left, or the mouse's back button)");
        ImGui::SameLine();
        ImGui::BeginDisabled(g_apiHistoryPos < 0 || g_apiHistoryPos >= (int)g_apiHistory.size() - 1);
        ImGui::SetNextItemShortcut(ImGuiMod_Alt | ImGuiKey_RightArrow, ImGuiInputFlags_RouteGlobal);
        if (ImGui::SmallButton(ICON_FA_ARROW_RIGHT "##forward") || ImGui::IsMouseClicked(4))
            StepHistory(1);
        ImGui::EndDisabled();
        if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled))
            ImGui::SetTooltip("Forward (Alt+Right, or the mouse's forward button)");
        ImGui::SameLine();
        // 18 em, less on a phone: the buttons after it stay in view
        const ImGuiStyle& style = ImGui::GetStyle();
        float after = ImGui::CalcTextSize(ICON_FA_LIST " All").x + 2.f * style.FramePadding.x
                      + ImGui::CalcTextSize("| API pages").x + 3.f * style.ItemSpacing.x;
        ImGui::SetNextItemWidth((std::max)(6.f * em, (std::min)(18.f * em, ImGui::GetContentRegionAvail().x - after)));
        ImGui::InputTextWithHint("##apifilter", ICON_FA_SEARCH " a name, Python or C++", g_apiFilter, sizeof(g_apiFilter));
        ImGui::SameLine();
        bool listing = g_apiFilter[0] == '\0' && g_apiCandidates.empty();
        ImGui::BeginDisabled(listing);
        if (ImGui::SmallButton(ICON_FA_LIST " All"))
        {
            g_apiCandidates.clear();
            g_apiFilter[0] = '\0';
            g_apiRevealPending = true;
        }
        ImGui::EndDisabled();
        ImGui::SetItemTooltip("The whole list");
        ImGui::SameLine();
        ImGui::TextDisabled("|");
        ImGui::SameLine();
        RichMd::RenderTextAsLink("API pages", modules[0]->url.c_str());
        ImGui::SetItemTooltip("The reference of the module, on the web (every entry, searchable)");

        // Two zones, with a splitter: the list (the tree, the filter's results, the candidates), then the card
        float listHeight = ImGui::GetContentRegionAvail().y * 0.45f;
        ImGui::BeginChild("api_list", ImVec2(0.f, listHeight), ImGuiChildFlags_Borders | ImGuiChildFlags_ResizeY);
        static std::string lastFilter;  // the results replace the tree: back to the top when the filter changes
        if (lastFilter != g_apiFilter)
        {
            lastFilter = g_apiFilter;
            ImGui::SetScrollY(0.f);
        }
        if (g_apiFilter[0] != '\0')
            ShowApiFilterResults(modules, python);
        else if (!g_apiCandidates.empty())
        {
            ImGui::TextWrapped("Several entries have this name:");
            for (size_t i = 0; i < g_apiCandidates.size(); ++i)
            {
                const ApiRef& ref = g_apiCandidates[i];
                if (ImGui::Selectable((ListLabel(ref, python) + "##cand" + std::to_string(i)).c_str()))
                {
                    SelectEntry(ref);
                    g_apiCandidates.clear();
                    break;
                }
                ImGui::SameLine();
                ImGui::TextDisabled("%s", python ? ref.CppName().c_str() : ListLabel(ref, true).c_str());
            }
        }
        else
            ShowApiBrowser(modules, python);
        ImGui::EndChild();

        // The card, on a slightly lighter background than the list
        ImGui::PushStyleColor(ImGuiCol_ChildBg, ImVec4(1.f, 1.f, 1.f, 0.035f));
        ImGui::BeginChild("api_card", ImVec2(0.f, 0.f), ImGuiChildFlags_AlwaysUseWindowPadding, ImGuiWindowFlags_None);
        if (g_apiCurrent.entry != nullptr)
            ShowApiCard(g_apiCurrent, python);
        else
        {
            ImGui::PushStyleColor(ImGuiCol_Text, ImGui::GetStyleColorVec4(ImGuiCol_TextDisabled));
            ImGui::TextWrapped("Select an entry above, or click a name in the code and press the book button.");
            ImGui::PopStyleColor();
        }
        ImGui::EndChild();
        ImGui::PopStyleColor();
    }
}

int DemoCodeViewer_GetCurrentFileIndex() { return g_currentFileIndex; }
bool DemoCodeViewer_GetShowPython() { return g_userPrefPython; }
void DemoCodeViewer_SetShowPython(bool show) { g_showPython = show; g_userPrefPython = show; }

void DemoCodeViewer_Show()
{
    bool pythonOnly = DemoCodeViewer_IsPythonOnlyMode();
    {
        static const std::string none;
        std::vector<DemoFileInfo> files = GetCurrentLibraryFiles();  // its demo first (e.g. with ?lib=ImPlot)
        RevealSelfTestStep(files.empty() ? none : g_codeFiles[files[0].baseName].cppContent);
    }

    // In Python-only mode, force Python display
    if (pythonOnly)
    {
        g_showPython = true;
        g_userPrefPython = true;
    }

    // Get files for current library
    auto files = GetCurrentLibraryFiles();

    // Tabs for file selection
    std::string tabBarId = "CodeViewerTabs_" + GetCurrentLibrary().name;
    if (ImGui::BeginTabBar(tabBarId.c_str()))
    {
        for (size_t i = 0; i < files.size(); ++i)
        {
            const auto& file = files[i];

            // In Python-only mode, skip files that have no Python equivalent
            if (pythonOnly && !file.hasPython)
                continue;

            std::string displayName = (g_showPython && file.hasPython) ? file.pyDisplayName() : file.cppDisplayName();

            ImGuiTabItemFlags flags = 0;
            // If we have a pending scroll for this file, select its tab
            if (!g_pendingScrollFile.empty() && g_pendingScrollFile == file.cppDisplayName())
                flags |= ImGuiTabItemFlags_SetSelected;
            // If pending API search, select the target tab
            if (g_pendingApiSearch && (int)i == g_pendingApiTabIndex)
                flags |= ImGuiTabItemFlags_SetSelected;

            // Tinted tabs for API reference files
            int colorsPushed = 0;
            if (file.isApiReference)
            {
                PushTabColors(ImVec4(0.15f, 0.25f, 0.40f, 1.0f), ImVec4(0.25f, 0.40f, 0.55f, 1.0f),
                              ImVec4(0.20f, 0.35f, 0.50f, 1.0f));
                colorsPushed = 3;
            }

            // The ID from the file, not from its label: the label changes with the language, the selection stays
            std::string tabLabel = displayName + "###" + file.baseName;
            if (ImGui::BeginTabItem(tabLabel.c_str(), nullptr, flags))
            {
                g_currentFileIndex = (int)i;
                ImGui::EndTabItem();
            }

            if (colorsPushed > 0)
                ImGui::PopStyleColor(colorsPushed);
        }

        // The API tab: the index of the library's modules (the card of an entry, the list of all)
        {
            ImGuiTabItemFlags flags = g_pendingApiTabSelect ? ImGuiTabItemFlags_SetSelected : 0;
            PushTabColors(ImVec4(0.15f, 0.35f, 0.25f, 1.0f), ImVec4(0.25f, 0.50f, 0.38f, 1.0f),
                          ImVec4(0.20f, 0.45f, 0.32f, 1.0f));
            if (ImGui::BeginTabItem(ICON_FA_BOOK " API", nullptr, flags))
            {
                g_currentFileIndex = (int)files.size();
                ImGui::EndTabItem();
            }
            ImGui::PopStyleColor(3);
            g_pendingApiTabSelect = false;
        }
        ImGui::EndTabBar();
    }

    if (files.empty())
    {
        ImGui::TextWrapped("No demo files configured");
        return;
    }

    // Clamp file index to valid range (may change when switching libraries); the API tab is files.size()
    if (g_currentFileIndex > (int)files.size())
        g_currentFileIndex = 0;

    // The index loads once per library (asynchronously on the web); the lookups below need it
    const std::vector<std::string>& apiModules = GetCurrentLibrary().apiModules;
    ApiIndex_Load(GetDemoCodeDir(), apiModules);
    ResolvePendingDeclaration();

    g_shownEditor = nullptr;
    if (g_currentFileIndex == (int)files.size())
    {
        ShowApiTab();
        return;
    }

    // Display the current file's editor — load lazily on first access
    const auto& currentFile = files[g_currentFileIndex];
#ifdef __EMSCRIPTEN__
    RequestFileLoad(currentFile);  // no-op if already Loading/Loaded/Failed
#else
    LoadFile(currentFile);         // no-op if already Loading/Loaded/Failed
#endif

    CodeFile& cf = g_codeFiles[currentFile.baseName];
    // Handle pending scroll (before computing showingPython, since it may switch language). It waits for the files:
    // on the web, they load at their first display (e.g. a narrow screen shows the code after a tap in the demo)
    bool filesLoading = cf.cppState == LoadState::Loading || cf.pyState == LoadState::Loading;
    bool jumped = false;  // both languages moved
    if (!g_pendingScrollFile.empty() && g_pendingScrollFile == currentFile.cppDisplayName() && g_pendingScrollLine > 0
        && !filesLoading)
    {
        bool scrolledPython = false;
        if (g_pendingScrollPython && cf.pyState == LoadState::Loaded)
        {
            ShowLine(cf, true, g_pendingScrollLine - 1);
            scrolledPython = true;
        }
        else
        {
            // A section: both languages show it (Python at its marker, when it has one), so that a switch of language
            // keeps it
            int pyLine = -1;
            if (cf.pyState == LoadState::Loaded && !g_pendingScrollSection.empty())
            {
                auto it2 = cf.pyMarkers.find(g_pendingScrollSection);
                if (it2 != cf.pyMarkers.end())
                    pyLine = it2->second;
            }
            cf.cppEditor.ClearMarkers();
            cf.pyEditor.ClearMarkers();
            if (cf.cppState == LoadState::Loaded)
                MarkLine(cf.cppEditor, g_pendingScrollLine - 1);
            if (pyLine > 0)
                MarkLine(cf.pyEditor, pyLine - 1);
            scrolledPython = g_userPrefPython && pyLine > 0;
        }
        // Auto-switch displayed language to match what we scrolled
        if (g_userPrefPython || g_pendingScrollPython)
            g_showPython = scrolledPython;
        g_pendingScrollLine = -1;
        g_pendingScrollFile.clear();
        g_pendingScrollSection.clear();
        g_pendingScrollPython = false;
        jumped = true;
    }

    bool showingPython = g_showPython && cf.pyState == LoadState::Loaded;
    LoadState activeState = showingPython ? cf.pyState : cf.cppState;
    std::string displayName = showingPython ? currentFile.pyDisplayName() : currentFile.cppDisplayName();

    // A switch of language keeps the section being read (the breadcrumb's): the other editor goes to its marker,
    // unless it shows that section already, or a jump just moved both
    if (cf.shownPython >= 0 && cf.shownPython != (int)showingPython && !jumped && !cf.readingSection.empty())
    {
        TextEditor& shownEditor = showingPython ? cf.pyEditor : cf.cppEditor;
        const OutlineNode& outline = OutlineOf(showingPython ? cf.pyContent : cf.cppContent);
        const OutlineNode* target = FindOutlineNode(outline, cf.readingSection);
        const OutlineNode* shown = SectionShown(shownEditor, outline, displayName);
        if (target != nullptr && target->hasMarker && (shown == nullptr || shown->path != cf.readingSection))
        {
            shownEditor.SetCursor(TextEditor::DocPos(target->line - 1, 0));
            ScrollLineToTop(shownEditor, ImMax(target->line - 3, 0));
        }
    }
    cf.shownPython = showingPython;

    if (activeState == LoadState::Loading)
    {
        ImGui::Text(ICON_FA_SPINNER " Loading %s ...", currentFile.cppDisplayName().c_str());
        return;
    }
    if (activeState == LoadState::Failed)
    {
        const std::string& githubUrl = showingPython ? currentFile.pyGithubUrl : currentFile.cppGithubUrl;
        if (!githubUrl.empty())
        {
            ImGui::TextColored(ImVec4(1.f, 1.f, 0.5f, 1.f), "%s is not available locally.", displayName.c_str());
            bool clicked = ImGui::SmallButton(("View " + displayName + " on GitHub").c_str());
            ImmApp::BrowseToUrlOnItemClick(clicked, githubUrl.c_str());
        }
        else
        {
            ImGui::TextColored(ImVec4(1.f, 0.4f, 0.4f, 1.f), "Failed to load %s", displayName.c_str());
        }
        return;
    }

    TextEditor& editor = showingPython ? cf.pyEditor : cf.cppEditor;

    if (g_showPython && !currentFile.hasPython)
        ImGui::TextColored(ImVec4(1.f, 1.f, 0.5f, 1.f), "No Python code available for this demo");

    // Apply deferred match selection (frame 2 of GoToMatch: scroll left happened last frame)
    if (g_pendingMatch.has_value())
    {
        auto& m = g_pendingMatch.value();
        editor.SelectRegion(TextEditor::DocPos(m.startLine, m.startCol), TextEditor::DocPos(m.endLine, m.endCol));
        g_pendingMatch.reset();
    }

    // The identifier at the text cursor and its entries, for the API button and Ctrl+Shift+F. Never the selection:
    // the explorer selects the demo's marker line when the demo is hovered
    std::string apiWord = IdentifierAtCursor(editor);
    std::vector<ApiRef> apiHits = apiWord.empty() ? std::vector<ApiRef>{} : ApiIndex_Lookup(apiModules, apiWord);

    bool compact = ImGui::GetContentRegionAvail().x < HelloImGui::EmSize(kCompactWidthEm);

    // Top bar with line info and copy button
    {
        // Copy button
        ImGui::BeginDisabled(!editor.AnyCursorHasSelection());
        if (ImGui::Button(ICON_FA_COPY))
            editor.Copy();
        ImGui::EndDisabled();

        ImGui::SameLine();

        {
            bool clicked = ImGui::SmallButton(ICON_FA4_GITHUB " GitHub");
            auto pos = editor.GetMainCursorPosition();
            const std::string& githubUrl = showingPython ? currentFile.pyGithubUrl : currentFile.cppGithubUrl;
            if (!githubUrl.empty())
                ImmApp::BrowseToUrlOnItemClick(clicked, (githubUrl + "#L" + std::to_string(pos.line + 1)).c_str());
        }
        ImGui::SetItemTooltip("View this file on GitHub, at the cursor's line");

        ImGui::SameLine();

        // Search button
        if (ImGui::SmallButton(ICON_FA_SEARCH))
        {
            if (editor.AnyCursorHasSelection())
            {
                std::string sel = editor.GetCursorText(0);
                if (!sel.empty())
                    snprintf(g_searchBuffer, sizeof(g_searchBuffer), "%s", sel.c_str());
            }
            g_searchBarOpen = true;
            g_searchBarJustOpened = true;
        }
        ImGui::SetItemTooltip("Search (Ctrl+F).\n You may also right click in the editor below.");

        // What follows the API button: the line info (not when compact: the gutter shows the line numbers, the tab
        // names the file), then the checkboxes, which stay together
        char lineInfo[256] = "";
        if (!compact)
            snprintf(lineInfo, sizeof(lineInfo), "%6zu / %6zu  | %s", editor.GetMainCursorPosition().line + 1,
                     editor.GetLineCount(), displayName.c_str());
        float spacing = ImGui::GetStyle().ItemSpacing.x;
        float checkboxesWidth = CheckboxWidth("Wrap") + spacing + CheckboxWidth("API tooltips")
                                + (compact ? 0.f : spacing + CheckboxWidth("Minimap"));
        float restWidth = (compact ? 0.f : spacing + ImGui::CalcTextSize(lineInfo).x) + spacing + checkboxesWidth;

        ImGui::SameLine();

        // The API button: the entry of the identifier at the cursor, in the API tab; its label names the entry, so
        // that the user knows what a click will open. The label is cut to the room it has, so that what follows
        // does not move with the cursor: on the same line when it fits there beside a short label, else below
        float room = ImGui::GetContentRegionAvail().x;
        bool restBeside = room - restWidth >= ButtonWidth(ICON_FA_BOOK " ") + HelloImGui::EmSize(7.f);
        std::string apiLabel = ICON_FA_BOOK, cutName;  // the name, when the label cuts it
        if (!apiHits.empty())
        {
            std::string more = apiHits.size() > 1 ? " ..." : "";
            std::string name = showingPython ? apiHits[0].PyName() : apiHits[0].CppName();
            float nameRoom = (restBeside ? room - restWidth : room) - ButtonWidth((apiLabel + " " + more).c_str());
            std::string shown = ElidedToWidth(name, nameRoom);
            apiLabel += " " + shown + more;
            if (shown != name)
                cutName = name + "\n\n";
        }
        ImGui::BeginDisabled(apiHits.empty());
        if (ImGui::SmallButton((apiLabel + "###searchapi").c_str()))
            OpenApi(apiHits);
        if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled))
            ImGui::SetTooltip("%sThe API of the identifier at the cursor (Ctrl+Shift+F): click a name in the code, "
                              "then here.\nIts signatures in Python and C++, its doc, where the demo uses it.",
                              cutName.c_str());
        ImGui::EndDisabled();

        if (restBeside)
            ImGui::SameLine();
        if (!compact)
        {
            ImGui::TextUnformatted(lineInfo);
            SameLineIfFits(checkboxesWidth);
        }
        ImGui::Checkbox("Wrap", &g_wordWrap);
        ImGui::SetItemTooltip("Wrap long lines to the editor width");
        if (!compact)
        {
            ImGui::SameLine();
            ImGui::Checkbox("Minimap", &g_showMinimap);
            ImGui::SetItemTooltip("Show minimap on the right side of the editor");
        }
        ImGui::SameLine();
        ImGui::Checkbox("API tooltips", &g_apiTooltips);
        ImGui::SetItemTooltip("A tooltip with the API of the identifier under the mouse");
    }

    // Content string for search operations
    const std::string& content = showingPython ? cf.pyContent : cf.cppContent;

    // Handle pending API search (triggered by SearchInApi on previous frame)
    if (g_pendingApiSearch && currentFile.isApiReference && !content.empty())
    {
        SearchNext(editor, content, g_searchBuffer, g_searchCaseSensitive, g_searchMatchWord);
        g_pendingApiSearch = false;
    }

    // Search bar (shown when g_searchBarOpen)
    if (g_searchBarOpen)
    {
        if (ImGui::SmallButton(ICON_FA_TIMES "##closesearch"))
            g_searchBarOpen = false;
        ImGui::SameLine();

        float em = HelloImGui::EmSize();
        ImGui::SetNextItemWidth(15.f * em);
        if (g_searchBarJustOpened)
        {
            ImGui::SetKeyboardFocusHere();
            g_searchBarJustOpened = false;
        }
        if (ImGui::InputText("##search", g_searchBuffer, sizeof(g_searchBuffer),
                             ImGuiInputTextFlags_EnterReturnsTrue))
        {
            SearchNext(editor, content, g_searchBuffer, g_searchCaseSensitive, g_searchMatchWord);
        }
        ImGui::SameLine();
        bool canSearch = g_searchBuffer[0] != '\0' && !content.empty();
        ImGui::BeginDisabled(!canSearch);
        ImGui::SetNextItemShortcut(ImGuiKey_F3, ImGuiInputFlags_RouteGlobal);
        if (ImGui::SmallButton(ICON_FA_ARROW_DOWN))
            SearchNext(editor, content, g_searchBuffer, g_searchCaseSensitive, g_searchMatchWord);
        ImGui::SetItemTooltip("Next match (F3)");
        ImGui::SameLine();
        ImGui::SetNextItemShortcut(ImGuiKey_F3 | ImGuiMod_Shift, ImGuiInputFlags_RouteGlobal);
        if (ImGui::SmallButton(ICON_FA_ARROW_UP))
            SearchPrev(editor, content, g_searchBuffer, g_searchCaseSensitive, g_searchMatchWord);
        ImGui::SetItemTooltip("Previous match (Shift+F3)");
        ImGui::EndDisabled();
        SameLineIfFits(CheckboxWidth("Aa##casesensitive"));
        ImGui::SetNextItemShortcut(ImGuiKey_C | ImGuiMod_Alt, ImGuiInputFlags_RouteGlobal);
        ImGui::Checkbox("Aa##casesensitive", &g_searchCaseSensitive);
        ImGui::SetItemTooltip("Case sensitive (Alt+C)");
        SameLineIfFits(CheckboxWidth("Word##matchword"));
        ImGui::SetNextItemShortcut(ImGuiKey_W | ImGuiMod_Alt, ImGuiInputFlags_RouteGlobal);
        ImGui::Checkbox("Word##matchword", &g_searchMatchWord);
        ImGui::SetItemTooltip("Match whole word (Alt+W)");

        // Show match count: "current / total"
        if (g_searchBuffer[0] != '\0')
        {
            ImGui::SameLine();
            size_t cursorOff = CursorToOffset(editor, content);
            auto [current, total] = CountMatches(content, g_searchBuffer, g_searchCaseSensitive, g_searchMatchWord, cursorOff);
            if (total == 0)
                ImGui::TextColored(ImVec4(1.f, 0.4f, 0.4f, 1.f), "No matches");
            else
                ImGui::Text("%d / %d", current, total);
        }
    }

    // Ctrl+F shortcut: open search bar, or re-focus input if already open
    if (ImGui::IsKeyChordPressed(ImGuiMod_Ctrl | ImGuiKey_F))
    {
        g_searchBarOpen = true;
        g_searchBarJustOpened = true;
        std::string sel = editor.GetCursorText(0);
        if (!sel.empty())
            snprintf(g_searchBuffer, sizeof(g_searchBuffer), "%s", sel.c_str());
    }

    // The breadcrumb, in a demo file: the section of the reading line (from the demo's markers), and the outline
    // that a click on it opens (unfolded at that section); its button shows the section in the demo window
    const OutlineNode& outline = OutlineOf(showingPython ? cf.pyContent : cf.cppContent);
    if (!outline.children.empty())
    {
        const OutlineNode* section = SectionShown(editor, outline, displayName);
        cf.readingSection = section ? section->path : "";
        const ImGuiStyle& style = ImGui::GetStyle();

        // A tinted band: the two buttons belong together, apart from the toolbar. The button comes first: it keeps
        // its place while the path changes with the scroll
        ImVec2 bandMin = ImGui::GetCursorScreenPos();
        float pad = style.FramePadding.y, bandWidth = ImGui::GetContentRegionAvail().x;
        ImVec2 bandMax(bandMin.x + bandWidth, bandMin.y + ImGui::GetFrameHeight() + 2.f * pad);
        ImGui::GetWindowDrawList()->AddRectFilled(bandMin, bandMax, ImGui::GetColorU32(ImGuiCol_Header, 0.6f),
                                                  style.FrameRounding);
        ImGui::SetCursorScreenPos(ImVec2(bandMin.x + pad, bandMin.y + pad));
        // Full-size buttons, colored, to be seen: "play" in green, the search in blue. "Show demo" is always there
        // when the reveal can work (it reads the C++ demo: not in Python-only mode), so that the search keeps its
        // place; disabled before the first section, on a section that it cannot open, and while the demo beside the
        // code shows the section
        if (cf.cppState == LoadState::Loaded)
        {
            // Wide, the demo is beside the code (shown at each frame, before it); narrow, in the other pane, as the
            // reader left it: "Show demo" then leads back to a section shown there
            int frame = ImGui::GetFrameCount();
            bool demoBeside = g_demoShownFrame == frame;
            auto shown = section ? g_sectionInViewFrame.find(section->path) : g_sectionInViewFrame.end();
            bool inView = shown != g_sectionInViewFrame.end() && shown->second >= ImMin(g_demoShownFrame, frame - 1);
            bool revealable = section != nullptr && CanRevealInDemo(cf, section->path);

            // A blink when the reader settles on a section that the demo does not show (not while the path changes
            // with the scroll): two pulses. A flash after a reveal
            double now = ImGui::GetTime();
            ShowDemoBlink& blink = g_showDemoBlink;
            std::string path = section ? section->path : "";
            if (path != blink.path || inView != blink.inView)
                blink = {path, inView, now};
            float blinkTime = (float)(now - blink.since) - 0.4f;
            float pulse = revealable && !inView && blinkTime > 0.f && blinkTime < 1.f
                              ? 0.5f - 0.5f * ImCos(blinkTime * 4.f * IM_PI)
                              : 0.f;
            float flash = ImClamp(1.f - (float)(now - g_revealTime) / 0.8f, 0.f, 1.f);

            ImGui::BeginDisabled(!revealable || (demoBeside && inView && flash <= 0.f));
            ImVec4 green(0.16f, 0.42f, 0.26f, 1.f);
            PushButtonColors(ImLerp(green, ImVec4(0.45f, 0.85f, 0.55f, 1.f), ImMax(pulse, flash)),
                             ImVec4(0.22f, 0.55f, 0.34f, 1.f), ImVec4(0.26f, 0.63f, 0.39f, 1.f));
            if (ImGui::Button(ICON_FA_PLAY " Show demo"))
                ShowSectionInDemo(cf, section->path);
            ImGui::PopStyleColor(3);
            ImGui::EndDisabled();
            // The Dear ImGui demo's menus open windows and menu items, not tree nodes
            bool inMenus = GetCurrentLibrary().name == "ImGui"
                           && (path.rfind("Menu/", 0) == 0 || path.rfind("Examples/", 0) == 0
                               || path.rfind("Tools/", 0) == 0 || path.rfind("Using Dockspace", 0) == 0);
            if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled | ImGuiHoveredFlags_ForTooltip))
                ImGui::SetTooltip("%s", section == nullptr     ? "Scroll to a section of the demo, or search one"
                                        : inMenus              ? "This demo opens from the demo's menu bar"
                                        : !revealable          ? "This section cannot be opened from here"
                                        : demoBeside && inView ? "You are viewing this demo: it is on the left"
                                        : demoBeside           ? "Run this demo, on the left"
                                        : inView               ? "Back to this demo, in the Demo pane"
                                                               : "Run this demo, in the Demo pane");
            ImGui::SameLine();
        }
        // The path, as the search's door: the outline and its search open on a click
        float crumbWidth = ImGui::GetContentRegionAvail().x - ButtonWidth(ICON_FA_SEARCH " ") - pad;
        std::string crumb = std::string(ICON_FA_SEARCH " ")
                            + (section ? SectionCrumb(section->path, crumbWidth) : "Search the demos");
        PushButtonColors(ImVec4(0.18f, 0.32f, 0.52f, 1.f), ImVec4(0.25f, 0.42f, 0.66f, 1.f),
                         ImVec4(0.29f, 0.48f, 0.74f, 1.f));
        if (ImGui::Button((crumb + "##crumb").c_str()))
            ImGui::OpenPopup("##outline");
        ImGui::PopStyleColor(3);
        ImGui::SetItemTooltip("Search or browse the demo's sections");
        ImGui::SetCursorScreenPos(ImVec2(bandMin.x, bandMax.y + style.ItemSpacing.y));
        ImGui::Dummy(ImVec2(0.f, 0.f));  // the band's height, for the layout
        OutlinePopup(cf, currentFile, showingPython, section ? section->path : "");
    }

    // Ctrl+Shift+F shortcut: the API of the identifier at the cursor (as the book button)
    if (ImGui::IsKeyChordPressed(ImGuiMod_Ctrl | ImGuiMod_Shift | ImGuiKey_F) && !apiHits.empty())
        OpenApi(apiHits);

    // Use code font if available; smaller on a phone than its other text: the code needs the width, a button a finger
    auto codeFont = RichMd::GetCodeFont();
    float codeSize = codeFont.size * (g_narrowLayout ? kNarrowCodeFontScale : 1.f);
    if (codeFont.font)
        ImGui::PushFont(codeFont.font, codeSize);

    // Apply user display preferences to the active editor; its palette follows the theme (light on a light background)
    editor.SetPalette(IsLightTheme() ? TextEditor::GetLightPalette() : TextEditor::GetDarkPalette());
    editor.SetWordWrapEnabled(g_wordWrap);
    editor.SetShowMiniMapEnabled(g_showMinimap && !compact);
    // A phone: the line numbers and a wide margin would take a quarter of the width (the breadcrumb says where it is)
    editor.SetShowLineNumbersEnabled(!g_narrowLayout);
    editor.SetTextLeftMargin(g_narrowLayout ? 1 : 2);
    editor.SetLineFoldingEnabled(!g_narrowLayout);  // its arrows: too small for a finger, and a glyph of width

    // Use unique ID per file and language to keep cursor/scroll state independent
    std::string editorId = std::string("##code_") + displayName;
    ImVec2 editorSize = ImGui::GetContentRegionAvail();
    // A phone: a jump also scrolls sideways past the indentation that all the lines in view share (none is cut). At the
    // frame after the jump's: the editor's jump sets its scroll back to the first column
    if (auto dedent = g_pendingDedents.find(&editor); dedent != g_pendingDedents.end())
    {
        if (!g_narrowLayout)
            g_pendingDedents.erase(dedent);
        else if (!dedent->second.jumped)
            dedent->second.jumped = true;
        else
        {
            int rows = (int)(editorSize.y / ImGui::GetFontSize());
            int indent = CommonIndent(editor, dedent->second.topLine, rows);
            ImGui::SetNextWindowScroll(ImVec2((float)indent * ImGui::CalcTextSize("#").x, -1.f));
            g_pendingDedents.erase(dedent);
        }
    }
    editor.Render(editorId.c_str(), editorSize, false);
    g_shownEditor = &editor;
    {
        // The reading line, for the breadcrumb (drawn above the editor: at the next frame): a quarter down the visible
        // code, so that a section that starts near the top is the current one
        ImVec2 r = ImGui::GetItemRectMin(), size = ImGui::GetItemRectSize();
        g_editorReadingLine[displayName] =
            (int)editor.GetDocPosAtMousePos(ImVec2(r.x + size.x * 0.5f, r.y + size.y * 0.25f)).line + 1;
    }

    // Hover: a tooltip with the API of the identifier under the mouse (the desktop's complement of the API button)
    if (g_apiTooltips && ImGui::IsItemHovered(ImGuiHoveredFlags_DelayNormal | ImGuiHoveredFlags_Stationary)
        && !ImGui::IsPopupOpen("CodeEditorContext") && editor.IsMousePosOverGlyph(ImGui::GetMousePos()))
    {
        auto pos = editor.GetDocPosAtMousePos(ImGui::GetMousePos());
        std::vector<ApiRef> hits = HitsAt(editor.GetLineText(pos.line), pos.index);
        if (!hits.empty())
        {
            if (codeFont.font)
                ImGui::PopFont();
            ImGui::BeginTooltip();
            ShowApiTooltip(hits[0], showingPython, hits.size());
            ImGui::EndTooltip();
            if (codeFont.font)
                ImGui::PushFont(codeFont.font, codeSize);
        }
    }

    // Right-click context menu on the editor
    static std::string rightClickWord;
    static std::vector<ApiRef> rightClickHits;
    static std::string rightClickSection;
    if (ImGui::IsItemClicked(ImGuiMouseButton_Right))
    {
        // The API item: the identifier under the mouse (never the selection). The find items: the selection, else the word
        std::string sel = editor.GetCursorText(0);
        rightClickWord = !sel.empty() ? sel : editor.GetWordAtMousePos(ImGui::GetMousePos());
        auto pos = editor.GetDocPosAtMousePos(ImGui::GetMousePos());
        std::string identifier = ApiIndex_IdentifierAt(editor.GetLineText(pos.line), pos.index);
        rightClickHits = identifier.empty() ? std::vector<ApiRef>{} : ApiIndex_Lookup(apiModules, identifier);
        const OutlineNode* section = nullptr;  // the section item: the clicked line's
        FindSectionAt(outline, (int)pos.line + 1, section);
        rightClickSection = section ? section->path : "";
        if (!rightClickWord.empty() || !rightClickHits.empty() || !rightClickSection.empty())
            ImGui::OpenPopup("CodeEditorContext");
    }
    if (ImGui::BeginPopup("CodeEditorContext"))
    {
        if (codeFont.font)
            ImGui::PopFont(); // restore font for menu

        if (!rightClickSection.empty() && cf.cppState == LoadState::Loaded)
        {
            std::string label = ICON_FA_PLAY " Show demo: "
                                + SectionCrumb(rightClickSection, ImGui::GetFontSize() * 20.f);
            if (ImGui::MenuItem(label.c_str(), nullptr, false, CanRevealInDemo(cf, rightClickSection)))
                ShowSectionInDemo(cf, rightClickSection);
            if (g_linksEnabled && ImGui::MenuItem(ICON_FA_LINK " Copy link to this demo"))
                ImGui::SetClipboardText(SectionLink(rightClickSection).c_str());
            ImGui::Separator();
        }

        std::string truncSel = rightClickWord.substr(0, 30) + (rightClickWord.size() > 30 ? "..." : "");

        if (!rightClickHits.empty())
        {
            std::string name = showingPython ? rightClickHits[0].PyName() : rightClickHits[0].CppName();
            std::string label = std::string(ICON_FA_BOOK " API: ") + name + (rightClickHits.size() > 1 ? " ..." : "");
            if (ImGui::MenuItem(label.c_str()))
                OpenApi(rightClickHits);
            ImGui::Separator();
        }

        if (!rightClickWord.empty())
        {
            std::string menuLabel = "Find \"" + truncSel + "\" in this file";
            if (ImGui::MenuItem(menuLabel.c_str()))
            {
                snprintf(g_searchBuffer, sizeof(g_searchBuffer), "%s", rightClickWord.c_str());
                g_searchBarOpen = true;
                g_lastMatchOffset = CursorToOffset(editor, content);  // Next/Prev start from here
            }

            std::string findLabel = "Find \"" + truncSel + "\" in " + FirstApiFileName(showingPython);
            if (ImGui::MenuItem(findLabel.c_str()))
                SearchInApi(rightClickWord);
        }

        if (codeFont.font)
            ImGui::PushFont(codeFont.font, codeSize);

        ImGui::EndPopup();
    }

    if (codeFont.font)
        ImGui::PopFont();
}

void DemoCodeViewer_NoteSectionInView(const char* section)
{
    g_sectionInViewFrame[section] = ImGui::GetFrameCount();
}

bool DemoCodeViewer_SearchField(float width, bool demoShown)
{
    std::vector<DemoFileInfo> files = GetCurrentLibraryFiles();  // the demo first
    if (files.empty())
        return false;
    CodeFile& cf = g_codeFiles[files[0].baseName];
    bool python = g_showPython && cf.pyState == LoadState::Loaded;
    bool loaded = (python ? cf.pyState : cf.cppState) == LoadState::Loaded;  // DemoCodeViewer_PreloadDemoFile
    if (loaded && OutlineOf(python ? cf.pyContent : cf.cppContent).children.empty())
        return false;  // a demo without sections
    // A button that looks like a text field, with its placeholder: a field says "search" in a still frame (a
    // magnifier alone could mean a zoom). The label as long as the width allows; the ID without it (###)
    float available = width > 0.f ? width : ImGui::GetContentRegionAvail().x + width;
    const char* label = ICON_FA_SEARCH " Search the demos";
    if (ButtonWidth(label) > available)
        label = ICON_FA_SEARCH " Search";
    if (ButtonWidth(label) > available)
        label = ICON_FA_SEARCH;
    ImGui::PushStyleColor(ImGuiCol_Button, ImGui::GetStyleColorVec4(ImGuiCol_FrameBg));
    ImGui::PushStyleColor(ImGuiCol_ButtonHovered, ImGui::GetStyleColorVec4(ImGuiCol_FrameBgHovered));
    ImGui::PushStyleColor(ImGuiCol_ButtonActive, ImGui::GetStyleColorVec4(ImGuiCol_FrameBgActive));
    ImGui::PushStyleColor(ImGuiCol_Text, ImGui::GetStyleColorVec4(ImGuiCol_TextDisabled));
    ImGui::PushStyleVar(ImGuiStyleVar_ButtonTextAlign, ImVec2(0.f, 0.5f));
    ImGui::BeginDisabled(!loaded);
    if (ImGui::Button((std::string(label) + "###search_demos").c_str(), ImVec2(width, 0.f)))
        ImGui::OpenPopup("##outline");
    ImGui::EndDisabled();
    ImGui::PopStyleVar();
    ImGui::PopStyleColor(4);
    ImGui::SetItemTooltip("Search the demos");
    // The popup over the field: its own search field takes the place of this one, with the keyboard
    const ImGuiStyle& style = ImGui::GetStyle();
    ImVec2 fieldMin = ImGui::GetItemRectMin();
    float fieldWidth = ImGui::GetItemRectSize().x;
    ImGui::SetNextWindowPos(ImVec2(fieldMin.x - style.WindowPadding.x, fieldMin.y - style.WindowPadding.y),
                            ImGuiCond_Appearing);
    // The current section: the one the code shows, or will show (a tap in the demo moved it)
    const std::string& current = !g_pendingScrollSection.empty() ? g_pendingScrollSection : cf.readingSection;
    float popupWidth = fieldWidth + 2.f * style.WindowPadding.x;
    const OutlineNode* clicked = OutlinePopup(cf, files[0], python, current, popupWidth);
    return clicked != nullptr && demoShown && !CanRevealInDemo(cf, clicked->path);
}

ImGuiExplorerCodeTextRect DemoCodeViewer_TextRectOnScreen(const std::string& text)
{
    ImGuiExplorerCodeTextRect rect;
    if (g_shownEditor == nullptr || text.empty())
        return rect;
    TextEditor& editor = *g_shownEditor;
    // From the first visible row: a line is at that row or below (folded lines take no row)
    for (size_t line = editor.GetFirstVisibleRow(); line < editor.GetLineCount(); ++line)
    {
        if (editor.DocPos2VisPos(TextEditor::DocPos(line, 0)).row >= editor.GetLastVisibleRow())
            break;
        std::string lineText = editor.GetLineText(line);
        size_t byte = lineText.find(text);
        if (byte == std::string::npos)
            continue;
        auto glyphs = [&](size_t end) {  // a position counts glyphs, not bytes (UTF-8)
            return (size_t)std::count_if(lineText.begin(), lineText.begin() + (std::ptrdiff_t)end,
                                         [](char c) { return ((unsigned char)c & 0xC0) != 0x80; });
        };
        TextEditor::DocPos first(line, glyphs(byte)), last(line, glyphs(byte + text.size()));
        if (!editor.IsDocPosVisible(first))
            continue;
        rect.visible = true;
        rect.min = editor.DocPos2ScreenPos(first);
        rect.max = editor.DocPos2ScreenPos(last);
        rect.max.y += editor.GetLineHeight();
        return rect;
    }
    return rect;
}

void DemoCodeViewer_NoteDemoShown()
{
    g_demoShownFrame = ImGui::GetFrameCount();
}

void DemoCodeViewer_NoteNarrowLayout(bool narrow)
{
    g_narrowLayout = narrow;
}

void DemoCodeViewer_PlaceMenuWindow(ImVec2 pos, ImVec2 size)
{
    if (g_menuWindowToPlace.empty())
        return;
    ImGuiWindow* window = ImGui::FindWindowByName(g_menuWindowToPlace.c_str());
    if (window != nullptr && window->Active)
    {
        ImGui::SetWindowPos(window, pos);
        ImGui::SetWindowSize(window, size);
        g_menuWindowToPlace.clear();
    }
    else if (ImGui::GetFrameCount() - g_menuWindowFrame > 10)  // it did not appear
        g_menuWindowToPlace.clear();
}

bool DemoCodeViewer_TakeShowDemoRequest()
{
    bool requested = g_showDemoRequested;
    g_showDemoRequested = false;
    return requested;
}

bool DemoCodeViewer_IsRevealTarget(const char* section)
{
    return !g_revealTarget.empty() && g_revealTarget == section;
}

bool DemoCodeViewer_TakeRevealTarget(const char* section)
{
    if (g_revealTarget.empty() || g_revealTarget != section)
        return false;
    if (--g_revealScrolls <= 0)
        g_revealTarget.clear();
    g_revealSelfTest.fired = true;
    return true;
}

int DemoCodeViewer_GetPythonLineForSection(const char* cppFilename, const char* section)
{
    if (!section || section[0] == '\0') return -1;
    // Find the baseName by stripping the extension from cppFilename
    std::string cpp(cppFilename);
    auto dot = cpp.rfind('.');
    if (dot == std::string::npos) return -1;
    std::string baseName = cpp.substr(0, dot);
    auto it = g_codeFiles.find(baseName);
    if (it == g_codeFiles.end() || it->second.pyState != LoadState::Loaded) return -1;
    auto it2 = it->second.pyMarkers.find(section);
    if (it2 == it->second.pyMarkers.end()) return -1;
    return it2->second;  // 1-based line number
}

void DemoCodeViewer_ShowCodeAt(const char* filename, int line, const char* section)
{
    // Store the request - will be processed on next render
    g_pendingScrollFile = filename;
    g_pendingScrollLine = line;
    g_pendingScrollSection = section ? section : "";

    // Switch to the correct tab (within current library)
    int idx = FindFileIndexInCurrentLibrary(filename);
    if (idx >= 0)
    {
        g_currentFileIndex = idx;
    }
}

void DemoCodeViewer_EnableLinks(const std::string& demoRequest)
{
    g_linksEnabled = true;
    g_sectionRequest = demoRequest;
}

void DemoCodeViewer_UpdateLinks()
{
    if (!g_linksEnabled)
        return;
    std::vector<DemoFileInfo> files = GetCurrentLibraryFiles();
    if (files.empty())
        return;
    CodeFile& cf = g_codeFiles[files[0].baseName];
    SectionRequestStep(cf, files[0]);
    AddressBarStep(cf);
}

bool DemoCodeViewer_CopyLinkMenuItem()
{
    if (!g_linksEnabled)
        return false;
    std::vector<DemoFileInfo> files = GetCurrentLibraryFiles();
    if (files.empty())
        return false;
    const CodeFile& cf = g_codeFiles[files[0].baseName];
    if (!ImGui::MenuItem(ICON_FA_LINK " Copy link to this demo"))
        return false;
    ImGui::SetClipboardText(SectionLink(CurrentSection(cf)).c_str());  // no section: the library alone
    return true;
}

void DemoCodeViewer_PreloadDemoFile()
{
    auto files = GetCurrentLibraryFiles();
    if (files.empty())
        return;
#ifdef __EMSCRIPTEN__
    RequestFileLoad(files[0]);  // the demo's source comes first
#else
    LoadFile(files[0]);
#endif
}

bool DemoCodeViewer_IsPythonOnlyMode()
{
    return g_pythonOnlyMode;
}

void DemoCodeViewer_SetupPythonMode(const std::string& pythonPackagePath)
{
    if (pythonPackagePath.empty() || g_pythonOnlyMode) return;
    g_pythonOnlyMode = true;
    g_pythonPackageRoot = pythonPackagePath;
    g_pyDemoCodeDir = pythonPackagePath + "/demos_python/demos_imgui_explorer";
}
