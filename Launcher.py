import customtkinter as ctk


class ConnectWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.name = None
        self.host = None
        self.prot = None

        self.title("Agar.io Launcher")
        self.geometry("300x400")

        ctk.CTkLabel(
            self, text="Connect to server:", font=("Comic Sans MS", 20, "bold")
        ).pack(pady=15, padx=20, anchor="w", fill="x")

        self.name_entry = ctk.CTkEntry(
            self, placeholder_text="Enter Name: ", height=50
        )
        self.name_entry.pack(pady=15, padx=20, anchor="w", fill="x")

        self.host_entry = ctk.CTkEntry(
            self, placeholder_text="Enter Host: ", height=50
        )
        self.host_entry.pack(pady=15, padx=20, anchor="w", fill="x")

        self.port_entry = ctk.CTkEntry(
                    self, placeholder_text="Enter Port: ", height=50
        )
        self.port_entry.pack(pady=15, padx=20, anchor="w", fill="x")

        ctk.CTkButton(self, text="Join", command=self.open_game, height=50).pack(
            pady=15, padx=20, fill="x"
        )

    def open_game(self):
        self.name = self.name_entry.get()
        self.host = self.host_entry.get()
        self.port = self.port_entry.get()
        self.destroy()