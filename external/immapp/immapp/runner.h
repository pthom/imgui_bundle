#pragma once
#include "hello_imgui/hello_imgui.h"
#ifdef IMGUI_BUNDLE_WITH_IMGUI_NODE_EDITOR
#include "imgui-node-editor/imgui_node_editor.h"
#endif
#include "imgui_rich_md/rich_md.h"

#include <optional>


namespace ImmApp
{
#ifdef IMGUI_BUNDLE_WITH_IMGUI_NODE_EDITOR
    using NodeEditorConfig = ax::NodeEditor::Config;
    using NodeEditorContext = ax::NodeEditor::EditorContext;
#endif

    using VoidFunction = std::function<void(void)>;

    using ScreenSize = HelloImGui::ScreenSize;
    using HelloImGui::DefaultWindowSize;

    /////////////////////////////////////////////////////////////////////////////////////////
    //
    // AddOnParams: require specific ImGuiBundle packages (markdown, node editor, texture viewer)
    // to be initialized at startup.
    //
    /////////////////////////////////////////////////////////////////////////////////////////
    struct AddOnsParams
    {
        // Set withImplot=true if you need to plot graphs with implot
        bool withImplot = false;
        // Set withImplot3d=true if you need to plot 3d graphs with implot3d
        bool withImplot3d = false;

        // Set withMarkdown=true if you need to render Markdown
        // (alternatively, you can set withMarkdownOptions)
        bool withMarkdown = false;

        // Set withNodeEditor=true if you need to render a node editor
        // (alternatively, you can set withNodeEditorConfig)
        bool withNodeEditor = false;

        // Set withTexInspect=true if you need to use imgui_tex_inspect
        bool withTexInspect = false;

        // Set withImAnim=true if you need to use ImAnim.
        // If true, then iam_update_begin_frame() and iam_clip_update() will be called automatically at each frame
        bool withImAnim = false;

        // Set withLatex=true to enable native LaTeX math rendering in markdown
        // (via MicroTeX). Implies withMarkdown=true. The $...$ and $$...$$
        // syntaxes will be parsed as inline / display math formulas.
        // Requires building with IMGUI_BUNDLE_WITH_MICROTEX=ON (default when FreeType is available).
        bool withLatex = false;

#ifdef IMGUI_BUNDLE_WITH_IMGUI_NODE_EDITOR
        // You can tweak NodeEditorConfig (but this is optional).
        // Without it, ImmApp's node editor sets ForceWindowContentWidthToNodeWidth: widgets inside a node use the node's
        // width (a config of your own keeps the node editor's default, false).
        std::optional<NodeEditorConfig> withNodeEditorConfig = std::nullopt;

        // If true, the colors of every node editor follow the ImGui colors
        // (i.e. if using a light theme, the node editor will use a light theme, etc.)
        // They are set at the start of each ed::Begin(): push your own colors (ed::PushStyleColor) after it.
        // If you set this to false, you can set the node editor style manually.
        // (Note: you can also the theme via RunnerParams.imguiParams.tweakedTheme)
        bool updateNodeEditorColorsFromImguiColors = true;
#endif

        // You can tweak MarkdownOptions (but this is optional)
        std::optional<RichMd::MarkdownOptions> withMarkdownOptions = std::nullopt;
    };


    /////////////////////////////////////////////////////////////////////////////////////////
    //
    // Helpers to run an app from C++
    //
    /////////////////////////////////////////////////////////////////////////////////////////
    // Run an application using HelloImGui params + some addons
    void Run(HelloImGui::RunnerParams& runnerParams, const AddOnsParams& addOnsParams = AddOnsParams());
    void Run(const HelloImGui::SimpleRunnerParams& simpleParams, const AddOnsParams& addOnsParams = AddOnsParams());

    /////////////////////////////////////////////////////////////////////////////////////////
    //
    // Helpers to run an app from Python (using named parameters)
    //
    /////////////////////////////////////////////////////////////////////////////////////////
    // Helper to run an app inside imgui_bundle, using HelloImGui:
    //
    // (HelloImGui::SimpleRunnerParams)
    //     - `guiFunction`: the function that will render the ImGui widgets
    //     - `windowTitle`: title of the window
    //     - `windowSizeAuto`: if true, autosize the window from its inner widgets
    //     - `windowRestorePreviousGeometry`: if true, restore window size and position from last run
    //     - `windowSize`: size of the window
    //     - `fpsIdle`: fps of the application when idle
    //
    // (ImmApp::AddOnsParams)
    //     - `with_implot`: if True, then a context for implot will be created/destroyed automatically
    //     - `with_markdown` / `with_markdown_options`: if specified, then  the markdown context will be initialized
    //       (i.e. required fonts will be loaded)
    //     - `with_latex`: if True, enable native LaTeX math rendering in markdown (implies with_markdown)
    //     - `with_node_editor` / `with_node_editor_config`: if specified, then a context for imgui_node_editor
    //       will be created automatically.
    void Run(
        // HelloImGui::SimpleRunnerParams below:
        const VoidFunction& guiFunction,
        const std::string& windowTitle = "",
        bool windowSizeAuto = false,
        bool windowRestorePreviousGeometry = false,
        const ScreenSize& windowSize = DefaultWindowSize,
        float fpsIdle = 10.f,
        bool topMost = false,
        bool iniDisable = false,

        // AddOnsParams below:
        bool withImplot = false,
        bool withImplot3d = false,
        bool withMarkdown = false,
        bool withNodeEditor = false,
        bool withTexInspect = false,
        bool withImAnim = false,
        bool withLatex = false,
#ifdef IMGUI_BUNDLE_WITH_IMGUI_NODE_EDITOR
        const std::optional<NodeEditorConfig>& withNodeEditorConfig = std::nullopt,
#endif
        const std::optional<RichMd::MarkdownOptions> & withMarkdownOptions = std::nullopt
    );

    // Run an application with markdown
    void RunWithMarkdown(
        // HelloImGui::SimpleRunnerParams below:
        const VoidFunction& guiFunction,
        const std::string& windowTitle = "",
        bool windowSizeAuto = false,
        bool windowRestorePreviousGeometry = false,
        const ScreenSize& windowSize = DefaultWindowSize,
        float fpsIdle = 10.f,
        bool topMost = false,
        bool iniDisable = false,

        // AddOnsParams below:
        bool withImplot = false,
        bool withImplot3d = false,
        bool withNodeEditor = false,
        bool withTexInspect = false,
        bool withImAnim = false,
        bool withLatex = false,
#ifdef IMGUI_BUNDLE_WITH_IMGUI_NODE_EDITOR
        const std::optional<NodeEditorConfig>& withNodeEditorConfig = std::nullopt,
#endif
        const std::optional<RichMd::MarkdownOptions> & withMarkdownOptions = std::nullopt
    );


    /////////////////////////////////////////////////////////////////////////////////////////
    //
    // Dpi aware utilities (which call the same utilities from HelloImGui)
    //
    /////////////////////////////////////////////////////////////////////////////////////////

    // EmSize() returns the visible font size on the screen. For good results on HighDPI screens, always scale your
    // widgets and windows relatively to this size.
    // It is somewhat comparable to the [em CSS Unit](https://lyty.dev/css/css-unit.html).
    // EmSize() = ImGui::GetFontSize()
    float EmSize();

    // EmSize(nbLines) returns a size corresponding to nbLines text lines
    float EmSize(float nbLines);

    // EmToVec2() returns an ImVec2 that you can use to size or place your widgets in a DPI independent way
    // (pass sizes that are proportional to the font height)
    ImVec2 EmToVec2(float x, float y);
    ImVec2 EmToVec2(ImVec2 v);

    // PixelsToEm() converts a Vec2 in pixels to a Vec2 in em
    ImVec2 PixelsToEm(ImVec2 pixels);
    // PixelSizeToEm() converts a size in pixels to a size in em
    float  PixelSizeToEm(float pixelSize);

    /////////////////////////////////////////////////////////////////////////////////////////
    //
    // Utility for ImGui node editor & NanoVG
    //
    /////////////////////////////////////////////////////////////////////////////////////////
#ifdef IMGUI_BUNDLE_WITH_IMGUI_NODE_EDITOR
    NodeEditorContext* DefaultNodeEditorContext();
    NodeEditorConfig* DefaultNodeEditorConfig();

    // NodeEditorSettingsLocation returns the path to the json file for the node editor settings.
    std::string NodeEditorSettingsLocation(const HelloImGui::RunnerParams& runnerParams);

    // HasNodeEditorSettings returns true if the json file for the node editor settings exists.
    bool HasNodeEditorSettings(const HelloImGui::RunnerParams& runnerParams);

    // DeleteNodeEditorSettings deletes the json file for the node editor settings.
    void DeleteNodeEditorSettings(const HelloImGui::RunnerParams& runnerParams);

#endif


// =========================== HelloImGui::ManualRender ==================================
// ::code ImmApp::ManualRender

    namespace ManualRender
    {
        // Immapp::ManualRender is a namespace that groups functions, allowing fine-grained control over the rendering process:
        // - It is customizable like Immapp::Run: initialize it with `RunnerParams` and `AddOnsParams`.
        // - `ManualRender::Render()` will render the application for one frame:
        // - Ensure that `ManualRender::Render()` is triggered regularly (e.g., through a loop or other mechanism)
        //   to maintain responsiveness. This method must be called on the main thread.

        // Initializes the rendering with the full customizable `RunnerParams`.
        // This will initialize the platform backend (SDL, Glfw, etc.) and the rendering backend (OpenGL, Vulkan, etc.).
        // A reference to the user's `RunnerParams` is kept internally (similar to ImmApp::Run).
        void SetupFromRunnerParams(HelloImGui::RunnerParams& runnerParams, const AddOnsParams& addOnsParams = AddOnsParams());

        // Initializes the rendering with `SimpleRunnerParams`.
        // This will initialize the platform backend (SDL, Glfw, etc.) and the rendering backend (OpenGL, Vulkan, etc.).
        void SetupFromSimpleRunnerParams(const HelloImGui::SimpleRunnerParams& simpleParams, const AddOnsParams& addOnsParams = AddOnsParams());

        // Initializes the renderer with a simple GUI function and additional parameters.
        // This will initialize the platform backend (SDL, Glfw, etc.) and the rendering backend (OpenGL, Vulkan, etc.).
        void SetupFromGuiFunction(
            const VoidFunction& guiFunction,
            const std::string& windowTitle = "",
            bool windowSizeAuto = false,
            bool windowRestorePreviousGeometry = false,
            const ScreenSize& windowSize = DefaultWindowSize,
            float fpsIdle = 10.f,
            bool topMost = false,
            bool iniDisable = false,

            // AddOnsParams below:
            bool withImplot = false,
            bool withImplot3d = false,
            bool withMarkdown = false,
            bool withNodeEditor = false,
            bool withTexInspect = false,
            bool withImAnim = false,
            bool withLatex = false,
#ifdef IMGUI_BUNDLE_WITH_IMGUI_NODE_EDITOR
            const std::optional<NodeEditorConfig>& withNodeEditorConfig = std::nullopt,
#endif
            const std::optional<RichMd::MarkdownOptions> & withMarkdownOptions = std::nullopt
        );

        // Renders the current frame. Should be called regularly to maintain the application's responsiveness.
        void Render();

        // Tears down the renderer and releases all associated resources.
        // This will release the platform backend (SDL, Glfw, etc.) and the rendering backend (OpenGL, Vulkan, etc.).
        // After calling `TearDown()`, the InitFromXXX can be called with new parameters.
        void TearDown();
    } // namespace ManualRender

// ::endcode

} // namespace ImmApp
