"""
Global hotkey handler for start/stop recording shortcuts.
Uses keyboard library for system-wide keyboard hooks.
"""

import keyboard
import threading
from typing import Callable, Optional


class HotkeyHandler:
    """
    Manages global keyboard shortcuts for recording control.
    Runs in background and triggers callbacks when hotkeys pressed.
    """

    def __init__(self, start_hotkey: str = "ctrl+shift+f9", stop_hotkey: str = "ctrl+shift+f10"):
        """
        Initialize hotkey handler.

        Args:
            start_hotkey: Keyboard shortcut to start recording (e.g., "ctrl+shift+f9")
            stop_hotkey: Keyboard shortcut to stop recording (e.g., "ctrl+shift+f10")
        """
        self.start_hotkey = start_hotkey
        self.stop_hotkey = stop_hotkey

        self.start_callback: Optional[Callable] = None
        self.stop_callback: Optional[Callable] = None

        self.is_listening = False
        self.listener_thread = None

    def register_start_callback(self, callback: Callable):
        """
        Register callback function to call when start hotkey is pressed.

        Args:
            callback: Function to call (no arguments)
        """
        self.start_callback = callback

    def register_stop_callback(self, callback: Callable):
        """
        Register callback function to call when stop hotkey is pressed.

        Args:
            callback: Function to call (no arguments)
        """
        self.stop_callback = callback

    def start_listening(self):
        """
        Start listening for hotkeys in background.
        """
        if self.is_listening:
            print("Already listening for hotkeys")
            return

        print(f"\nHotkey Configuration:")
        print(f"  Start Recording: {self.start_hotkey.upper()}")
        print(f"  Stop Recording:  {self.stop_hotkey.upper()}")
        print("\nListening for hotkeys... (Press Ctrl+C to exit)\n")

        try:
            # Register hotkeys with keyboard library
            keyboard.add_hotkey(self.start_hotkey, self._on_start_hotkey, suppress=True)
            keyboard.add_hotkey(self.stop_hotkey, self._on_stop_hotkey, suppress=True)

            self.is_listening = True

        except Exception as e:
            print(f"Error registering hotkeys: {e}")
            print("\nTroubleshooting:")
            print("- Run the script as Administrator (required for global hotkeys)")
            print("- Check hotkey syntax (e.g., 'ctrl+shift+f9')")
            print("- Ensure hotkeys don't conflict with other applications")

    def _on_start_hotkey(self):
        """Internal: Called when start hotkey is pressed."""
        print(f"\n[HOTKEY] {self.start_hotkey.upper()} pressed - Starting recording...")

        if self.start_callback:
            # Run callback in separate thread to avoid blocking hotkey handler
            threading.Thread(target=self.start_callback, daemon=True).start()
        else:
            print("Warning: No start callback registered")

    def _on_stop_hotkey(self):
        """Internal: Called when stop hotkey is pressed."""
        print(f"\n[HOTKEY] {self.stop_hotkey.upper()} pressed - Stopping recording...")

        if self.stop_callback:
            # Run callback in separate thread to avoid blocking hotkey handler
            threading.Thread(target=self.stop_callback, daemon=True).start()
        else:
            print("Warning: No stop callback registered")

    def stop_listening(self):
        """
        Stop listening for hotkeys and clean up.
        """
        if not self.is_listening:
            return

        print("Stopping hotkey listener...")

        try:
            keyboard.remove_hotkey(self.start_hotkey)
            keyboard.remove_hotkey(self.stop_hotkey)
        except:
            pass

        self.is_listening = False
        print("Hotkey listener stopped")

    def wait_forever(self):
        """
        Block forever waiting for hotkeys.
        Useful for main thread to keep application running.
        """
        try:
            keyboard.wait()  # Block forever
        except KeyboardInterrupt:
            print("\nExiting...")
            self.stop_listening()


# Test function
if __name__ == "__main__":
    print("Hotkey Handler Test")
    print("This will test the global hotkey system.\n")

    def on_start():
        print(">>> START callback triggered!")

    def on_stop():
        print(">>> STOP callback triggered!")

    handler = HotkeyHandler()
    handler.register_start_callback(on_start)
    handler.register_stop_callback(on_stop)

    handler.start_listening()

    print("Try pressing the hotkeys:")
    print(f"  - {handler.start_hotkey.upper()} to trigger start")
    print(f"  - {handler.stop_hotkey.upper()} to trigger stop")
    print("  - Ctrl+C to exit\n")

    try:
        handler.wait_forever()
    except KeyboardInterrupt:
        print("\nTest interrupted")
    finally:
        handler.stop_listening()
