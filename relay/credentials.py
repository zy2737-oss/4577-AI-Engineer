"""Store Relay's OpenAI credential in the user's macOS Keychain."""
import sys

SERVICE = "Relay Capstone - OpenAI"
ACCOUNT = "openai-api-key"


def keychain_key():
    if sys.platform != "darwin":
        return None
    try:
        from keyring.backends.macOS import Keyring
    except ImportError:
        return None
    from keyring.errors import KeyringError
    try:
        return Keyring().get_password(SERVICE, ACCOUNT)
    except KeyringError:
        raise RuntimeError("Unlock your macOS Keychain or use a session key.") from None


def main():
    from tkinter import Tk, StringVar, ttk, messagebox
    from keyring.backends.macOS import Keyring
    from keyring.errors import KeyringError

    root = Tk()
    root.title("Relay · OpenAI API key")
    root.resizable(False, False)
    panel = ttk.Frame(root, padding=24)
    panel.grid()
    ttk.Label(panel, text="Save your OpenAI API key", font=("Helvetica", 18, "bold")).grid(sticky="w")
    ttk.Label(panel, text="Saved in this Mac’s Keychain, outside your project.").grid(sticky="w", pady=(6, 14))
    ttk.Label(panel, text="OpenAI API key").grid(sticky="w")
    field = ttk.Entry(panel, width=48, show="•", exportselection=False)
    field.grid(sticky="ew", pady=(3, 6))
    status = StringVar()
    ttk.Label(panel, textvariable=status).grid(sticky="w")
    buttons = ttk.Frame(panel)
    buttons.grid(sticky="e", pady=(10, 0))

    def save(event=None):
        value = field.get().strip()
        if not value.startswith("sk-") or len(value) < 12 or any(ch.isspace() for ch in value):
            status.set("Paste one complete OpenAI secret key, starting with sk-.")
            return
        try:
            Keyring().set_password(SERVICE, ACCOUNT, value)
        except KeyringError:
            status.set("Could not save. Unlock or allow access to your Keychain and retry.")
            return
        field.delete(0, "end")
        messagebox.showinfo("Relay", "Saved to Keychain. Open or refresh the OpenAI pilot in Relay.", parent=root)
        root.destroy()

    ttk.Button(buttons, text="Cancel", command=root.destroy).grid(row=0, column=0, padx=(0, 6))
    ttk.Button(buttons, text="Save to Keychain", command=save).grid(row=0, column=1)
    root.bind("<Return>", save)
    root.bind("<Escape>", lambda event: root.destroy())
    root.eval("tk::PlaceWindow . center")
    root.attributes("-topmost", True)
    root.after(400, lambda: root.attributes("-topmost", False))
    field.focus_force()
    root.after_idle(lambda: print("Relay key setup window is ready.", flush=True))
    root.mainloop()


if __name__ == "__main__":
    main()


def get_key(session_key=""):
    import os
    from pathlib import Path
    from dotenv import dotenv_values
    if session_key.strip():
        return session_key.strip()
    local = Path(__file__).resolve().parents[1] / ".env"
    return (os.getenv("OPENAI_API_KEY") or dotenv_values(local).get("OPENAI_API_KEY") or keychain_key() or "").strip()
