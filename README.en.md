# ScanRuler AI Studio v0.6.1

**English** · [Polski](README.md)

[![Buy me a coffee](assets/buycoffee-en.svg)](https://buycoffee.to/mziemb)

ScanRuler AI Studio is an independent Windows desktop app that connects Codex CLI to [ScanRuler](https://scanruler.com/) through MCP. Open a scan in your browser, describe the part you want to reconstruct, and use the activity log to follow measurements and CAD edits.

## Quick start

1. Install Python with Tkinter and the Windows `py` launcher. Make sure Codex CLI is on your PATH, sign in, and configure the `scanruler` MCP server. See the [ScanRuler project](https://github.com/CNCKitchen/ScanRuler) for setup instructions.
2. Run `start_windows.bat`. The launcher installs Pillow from `requirements.txt` and starts AI Studio.
3. English is the default on first launch. To switch to Polish, choose **Language → Polski** in the top-right corner. To switch back, choose **Język → English**. The app remembers your choice and preserves any instructions you wrote yourself.
4. Click **Open ScanRuler** and load an STL, OBJ or saved project in the browser. AI Studio uses the model open in that tab.
5. Click **Check setup** to look for Codex and the MCP configuration. **Run live MCP test (Codex)** checks the actual connection and may use your Codex allowance.
6. Enter your instructions. Choose **Save instructions and images without running** to inspect the generated prompt, or **Run Codex with current instructions** to start.

## Example task

> Reconstruct the mounting plate from the open scan. Measure the hole diameters and center distances from the mesh. Keep the best previous model, validate the solid and report the measured deviations before exporting STEP.

Images are optional. Paste a screenshot with **Ctrl+V** after using **PrtSc** or **Win+Shift+S**, or select **Add images**. Mark areas of interest with a rectangle or arrow. Use the scan for dimensions.

AI Studio saves the generated prompt as `latest_prompt.txt`, along with any annotated images, in `Documents\ScanRuler_AI_Studio` under your user folder. Click **Open output folder** to find them.

## Approvals and safety

- **Standard mode** uses the Codex sandbox. Non-interactive runs may reject MCP operations that need approval.
- **Open interactive Codex** starts a separate terminal session where you can approve individual operations. It does not share the active AI Studio conversation.
- **Allow automatic MCP writes** runs Codex with `--dangerously-bypass-approvals-and-sandbox`. This disables both approval prompts and sandbox isolation. The agent can run commands and modify files on your computer. Only enable this for trusted inputs in a trusted environment. The app requires explicit confirmation and resets this option on restart.

## Limitations

- MCP tools may still restrict writes and exports. Check tool results and validate measurements before relying on a model.
- CLI flags can vary by version. If `exec resume` reports an argument error, try **New Codex session**. The model stays open in ScanRuler.
- The run budget counts Codex launches. The iteration limit and RMS target are instructions to the model. They do not enforce a fixed number of model calls or guarantee a particular accuracy.
- **STOP** attempts to stop the running process. It cannot undo changes already made through MCP.
- Switching languages updates the interface and future prompts. Earlier log entries, messages from external tools and operating system dialogs may retain their original language.

## License

[GNU AGPL v3 only](LICENSE). Support through [BuyCoffee.to](https://buycoffee.to/mziemb) is optional.
