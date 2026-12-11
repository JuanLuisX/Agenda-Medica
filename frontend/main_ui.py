import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from api_client import AgendaAPI


class FrmPrincipal(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Agenda Médica - Panel Clínico")
        self.geometry("1040x680")
        self.minsize(780, 560)
        self.configure(bg="#F0FDFA")
        try:
            self.state("zoomed")
        except tk.TclError:
            pass

        self.citas_cache = []
        self._configurar_estilos()
        self._construir_ui()
        self.actualizar_panel()

    def _configurar_estilos(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Med.Treeview", background="white", foreground="#134E4A", fieldbackground="white", rowheight=30, font=("Segoe UI", 10), borderwidth=0)
        style.configure("Med.Treeview.Heading", background="#0F766E", foreground="white", font=("Segoe UI", 10, "bold"), relief="flat")
        style.map("Med.Treeview.Heading", background=[("active", "#115E59")])
        style.map("Med.Treeview", background=[("selected", "#CCFBF1")], foreground=[("selected", "#0F766E")])
        style.configure("TCombobox", padding=5, font=("Segoe UI", 10))

    def _construir_ui(self):
        sidebar = tk.Frame(self, bg="#0F766E", width=240)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="✚ CLÍNICA", font=("Segoe UI", 20, "bold"), bg="#0F766E", fg="white").pack(pady=(35, 2))
        tk.Label(sidebar, text="Agenda Médica", font=("Segoe UI", 11), bg="#0F766E", fg="#99F6E4").pack(pady=(0, 35))

        opciones = [
            ("👤  Registrar Paciente", self.ventana_paciente),
            ("🩺  Registrar Médico", self.ventana_medico),
            ("📅  Agendar Cita", self.ventana_agendar),
        ]
        for texto, cmd in opciones:
            btn = tk.Button(sidebar, text=texto, command=cmd, anchor="w", padx=20, pady=12, font=("Segoe UI", 11, "bold"), bg="#115E59", fg="white", bd=0, cursor="hand2")
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg="#14B8A6"))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg="#115E59"))
            btn.pack(fill="x", padx=16, pady=6)

        tk.Button(sidebar, text="↻ Actualizar Panel", command=lambda: self.actualizar_panel(True), font=("Segoe UI", 10, "bold"), bg="#0D9488", fg="white", pady=9, bd=0, cursor="hand2").pack(side="bottom", fill="x", padx=16, pady=24)

        main = tk.Frame(self, bg="#F0FDFA", padx=35, pady=28)
        main.pack(side="right", fill="both", expand=True)

        tk.Label(main, text="Panel de Control Médico", font=("Segoe UI", 22, "bold"), bg="#F0FDFA", fg="#134E4A").pack(anchor="w")
        self.lbl_estado = tk.Label(main, text="Verificando conexión...", font=("Segoe UI", 10, "bold"), bg="#F0FDFA", fg="#0F766E")
        self.lbl_estado.pack(anchor="w", pady=(4, 20))

        cards_frame = tk.Frame(main, bg="#F0FDFA")
        cards_frame.pack(fill="x", pady=(0, 20))
        self.lbl_total_pac = self._crear_tarjeta(cards_frame, "PACIENTES REGISTRADOS", "#0284C7")
        self.lbl_total_med = self._crear_tarjeta(cards_frame, "MÉDICOS DISPONIBLES", "#0D9488")
        self.lbl_total_cit = self._crear_tarjeta(cards_frame, "CITAS PENDIENTES", "#16A34A")

        hdr_agenda = tk.Frame(main, bg="#F0FDFA")
        hdr_agenda.pack(fill="x", pady=(5, 8))

        tk.Label(hdr_agenda, text="🔍 Buscar:", font=("Segoe UI", 10, "bold"), bg="#F0FDFA", fg="#134E4A").pack(side="left")
        self.var_busqueda = tk.StringVar()
        self.var_busqueda.trace_add("write", lambda *_: self._filtrar_tabla())
        ent_buscar = tk.Entry(hdr_agenda, textvariable=self.var_busqueda, font=("Segoe UI", 10), width=28, relief="solid", bd=1)
        ent_buscar.pack(side="left", padx=(6, 15), ipady=3)

        tk.Button(hdr_agenda, text="🗑 Cancelar Cita", bg="#DC2626", fg="white", font=("Segoe UI", 9, "bold"), padx=12, pady=5, bd=0, cursor="hand2", command=self.cancelar_cita_seleccionada).pack(side="right")
        tk.Button(hdr_agenda, text="✔ Marcar Completada", bg="#16A34A", fg="white", font=("Segoe UI", 9, "bold"), padx=12, pady=5, bd=0, cursor="hand2", command=self.completar_cita_seleccionada).pack(side="right", padx=(0, 8))

        frame_tabla = tk.Frame(main, bg="#F0FDFA")
        frame_tabla.pack(fill="both", expand=True)

        cols = [
            ("id", "ID", 45, "center"),
            ("fecha", "Fecha", 95, "center"),
            ("hora", "Hora", 70, "center"),
            ("paciente", "Paciente", 160, "w"),
            ("medico", "Médico", 160, "w"),
            ("especialidad", "Especialidad", 130, "w"),
            ("motivo", "Motivo", 160, "w"),
            ("estado", "Estado", 105, "center"),
        ]
        self.tabla_citas = ttk.Treeview(frame_tabla, columns=[c[0] for c in cols], show="headings", style="Med.Treeview")
        for col_id, texto, ancho, anchor in cols:
            self.tabla_citas.heading(col_id, text=texto)
            self.tabla_citas.column(col_id, width=ancho, anchor=anchor)

        self.tabla_citas.tag_configure("Completada", foreground="#64748B")
        self.tabla_citas.tag_configure("Programada", foreground="#0F766E")

        self.tabla_citas.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(frame_tabla, orient="vertical", command=self.tabla_citas.yview)
        self.tabla_citas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

    def _crear_tarjeta(self, parent, titulo, color):
        card = tk.Frame(parent, bg="white", bd=1, relief="solid", padx=20, pady=15)
        card.pack(side="left", fill="x", expand=True, padx=6)
        tk.Label(card, text=titulo, font=("Segoe UI", 9, "bold"), bg="white", fg="#64748B").pack(anchor="w")
        lbl_num = tk.Label(card, text="0", font=("Segoe UI", 24, "bold"), bg="white", fg=color)
        lbl_num.pack(anchor="w", pady=(2, 0))
        return lbl_num

    def _crear_modal(self, titulo, ancho, alto):
        win = tk.Toplevel(self)
        win.title(titulo)
        win.configure(bg="#F8FAFC")
        win.resizable(False, False)
        win.grab_set()
        win.bind("<Escape>", lambda e: win.destroy())
        win.update_idletasks()
        x = (win.winfo_screenwidth() - ancho) // 2
        y = (win.winfo_screenheight() - alto) // 2
        win.geometry(f"{ancho}x{alto}+{x}+{y}")
        return win

    def _campo(self, parent, etiqueta, widget_cls=tk.Entry, **kwargs):
        tk.Label(parent, text=etiqueta, font=("Segoe UI", 10), bg="#F8FAFC", fg="#334155").pack(anchor="w")
        w = widget_cls(parent, **kwargs)
        w.pack(fill="x", pady=(2, 10), ipady=3 if widget_cls is tk.Entry else 0)
        return w

   
    def ventana_paciente(self):
        win = self._crear_modal("Registrar Paciente", 380, 340)
        tk.Label(win, text="Nuevo Paciente", font=("Segoe UI", 15, "bold"), bg="#F8FAFC", fg="#0F766E").pack(pady=(18, 12))

        form = tk.Frame(win, bg="#F8FAFC")
        form.pack(padx=30, fill="x")
        ent_nombre = self._campo(form, "Nombre Completo:", font=("Segoe UI", 10), relief="solid", bd=1)
        ent_cedula = self._campo(form, "Cédula:", font=("Segoe UI", 10), relief="solid", bd=1)
        ent_telefono = self._campo(form, "Teléfono:", font=("Segoe UI", 10), relief="solid", bd=1)
        ent_nombre.focus()

        def guardar(e=None):
            nombre, cedula, telefono = ent_nombre.get().strip(), ent_cedula.get().strip(), ent_telefono.get().strip()
            if not nombre or not cedula:
                return messagebox.showwarning("Aviso", "Nombre y cédula son obligatorios.", parent=win)
            try:
                status, resp = AgendaAPI.registrar_paciente(nombre, cedula, telefono)
                if status == 201:
                    messagebox.showinfo("Éxito", "Paciente registrado correctamente.", parent=win)
                    self.actualizar_panel()
                    win.destroy()
                else:
                    messagebox.showerror("Error", resp.get("error", "No se pudo registrar."), parent=win)
            except Exception as err:
                messagebox.showerror("Error de conexión", str(err), parent=win)

        win.bind("<Return>", guardar)
        tk.Button(win, text="Guardar Paciente", bg="#0F766E", fg="white", font=("Segoe UI", 10, "bold"), width=20, pady=7, bd=0, cursor="hand2", command=guardar).pack(pady=12)

   
    def ventana_medico(self):
        win = self._crear_modal("Registrar Médico", 380, 290)
        tk.Label(win, text="Nuevo Médico", font=("Segoe UI", 15, "bold"), bg="#F8FAFC", fg="#0F766E").pack(pady=(18, 12))

        form = tk.Frame(win, bg="#F8FAFC")
        form.pack(padx=30, fill="x")
        ent_nombre = self._campo(form, "Nombre del Médico (ej. Dr. Juan Pérez):", font=("Segoe UI", 10), relief="solid", bd=1)
        especialidades = ["Medicina General", "Pediatría", "Cardiología", "Dermatología", "Ginecología", "Odontología", "Oftalmología", "Ortopedia"]
        cb_esp = self._campo(form, "Especialidad:", ttk.Combobox, values=especialidades)
        cb_esp.current(0)
        ent_nombre.focus()

        def guardar(e=None):
            nombre, esp = ent_nombre.get().strip(), cb_esp.get().strip()
            if not nombre or not esp:
                return messagebox.showwarning("Aviso", "Nombre y especialidad son obligatorios.", parent=win)
            try:
                status, resp = AgendaAPI.registrar_medico(nombre, esp)
                if status == 201:
                    messagebox.showinfo("Éxito", "Médico registrado correctamente.", parent=win)
                    self.actualizar_panel()
                    win.destroy()
                else:
                    messagebox.showerror("Error", resp.get("error", "No se pudo registrar."), parent=win)
            except Exception as err:
                messagebox.showerror("Error de conexión", str(err), parent=win)

        win.bind("<Return>", guardar)
        tk.Button(win, text="Guardar Médico", bg="#0F766E", fg="white", font=("Segoe UI", 10, "bold"), width=20, pady=7, bd=0, cursor="hand2", command=guardar).pack(pady=12)

   
    def ventana_agendar(self):
        win = self._crear_modal("Agendar Cita", 400, 460)
        tk.Label(win, text="Agendar Nueva Cita", font=("Segoe UI", 15, "bold"), bg="#F8FAFC", fg="#0F766E").pack(pady=(18, 12))

        form = tk.Frame(win, bg="#F8FAFC")
        form.pack(padx=30, fill="x")
        cb_paciente = self._campo(form, "Paciente:", ttk.Combobox, state="readonly")
        cb_medico = self._campo(form, "Médico:", ttk.Combobox, state="readonly")
        ent_fecha = self._campo(form, "Fecha (YYYY-MM-DD):", font=("Segoe UI", 10), relief="solid", bd=1)
        ent_fecha.insert(0, str(date.today()))
        ent_hora = self._campo(form, "Hora (HH:MM):", font=("Segoe UI", 10), relief="solid", bd=1)
        ent_hora.insert(0, "09:00")
        ent_motivo = self._campo(form, "Motivo:", font=("Segoe UI", 10), relief="solid", bd=1)

        try:
            pacientes_map = {f"{p['nombre']} ({p['cedula']})": p["id"] for p in AgendaAPI.obtener_pacientes()}
            medicos_map = {f"{m['nombre']} - {m['especialidad']}": m["id"] for m in AgendaAPI.obtener_medicos()}
            cb_paciente["values"] = list(pacientes_map.keys())
            cb_medico["values"] = list(medicos_map.keys())
            if cb_paciente["values"]:
                cb_paciente.current(0)
            if cb_medico["values"]:
                cb_medico.current(0)
        except Exception as err:
            messagebox.showerror("Error de conexión", str(err), parent=win)
            return win.destroy()

        def guardar(e=None):
            if not cb_paciente.get() or not cb_medico.get():
                return messagebox.showwarning("Aviso", "Seleccione paciente y médico.", parent=win)
            try:
                status, resp = AgendaAPI.agendar_cita(
                    pacientes_map[cb_paciente.get()],
                    medicos_map[cb_medico.get()],
                    ent_fecha.get().strip(),
                    ent_hora.get().strip(),
                    ent_motivo.get().strip(),
                )
                if status == 201:
                    messagebox.showinfo("Éxito", "Cita agendada con éxito.", parent=win)
                    self.actualizar_panel()
                    win.destroy()
                else:
                    messagebox.showerror("No disponible", resp.get("error", "Error al agendar."), parent=win)
            except Exception as err:
                messagebox.showerror("Error de conexión", str(err), parent=win)

        win.bind("<Return>", guardar)
        tk.Button(win, text="Confirmar Cita", bg="#0F766E", fg="white", font=("Segoe UI", 10, "bold"), width=20, pady=7, bd=0, cursor="hand2", command=guardar).pack(pady=10)

    
    def _filtrar_tabla(self):
        filtro = self.var_busqueda.get().strip().lower()
        self.tabla_citas.delete(*self.tabla_citas.get_children())
        for c in self.citas_cache:
            texto_fila = f"{c['fecha']} {c['hora']} {c['paciente']} {c['medico']} {c.get('especialidad', '')} {c.get('motivo', '')} {c['estado']}".lower()
            if filtro in texto_fila:
                self.tabla_citas.insert(
                    "",
                    "end",
                    tags=(c["estado"],),
                    values=(c["id"], c["fecha"], c["hora"], c["paciente"], c["medico"], c.get("especialidad", ""), c.get("motivo", ""), c["estado"]),
                )

    def completar_cita_seleccionada(self):
        sel = self.tabla_citas.selection()
        if not sel:
            return messagebox.showwarning("Aviso", "Selecciona una cita en la tabla.", parent=self)
        cita_id, paciente = self.tabla_citas.item(sel[0], "values")[0], self.tabla_citas.item(sel[0], "values")[3]
        try:
            AgendaAPI.completar_cita(cita_id)
            messagebox.showinfo("Actualizada", f"Cita de {paciente} marcada como Completada.", parent=self)
            self.actualizar_panel()
        except Exception as err:
            messagebox.showerror("Error de conexión", str(err), parent=self)

    def cancelar_cita_seleccionada(self):
        sel = self.tabla_citas.selection()
        if not sel:
            return messagebox.showwarning("Aviso", "Selecciona una cita en la tabla para cancelarla.", parent=self)
        valores = self.tabla_citas.item(sel[0], "values")
        cita_id, paciente, fecha, hora = valores[0], valores[3], valores[1], valores[2]
        if not messagebox.askyesno("Confirmar", f"¿Cancelar la cita #{cita_id} de {paciente} ({fecha} {hora})?", parent=self):
            return
        try:
            AgendaAPI.cancelar_cita(cita_id)
            messagebox.showinfo("Listo", "Cita cancelada correctamente.", parent=self)
            self.actualizar_panel()
        except Exception as err:
            messagebox.showerror("Error de conexión", str(err), parent=self)


    def actualizar_panel(self, alerta=False):
        try:
            pacientes = AgendaAPI.obtener_pacientes()
            medicos = AgendaAPI.obtener_medicos()
            self.citas_cache = AgendaAPI.obtener_citas()

            pendientes = sum(1 for c in self.citas_cache if c["estado"] == "Programada")
            self.lbl_total_pac.config(text=str(len(pacientes)))
            self.lbl_total_med.config(text=str(len(medicos)))
            self.lbl_total_cit.config(text=str(pendientes))
            self.lbl_estado.config(text="● Conectado al servidor médico", fg="#059669")

            self._filtrar_tabla()

            if alerta:
                messagebox.showinfo("Conexión Exitosa", f"Servidor activo.\nPacientes: {len(pacientes)} | Médicos: {len(medicos)} | Citas pendientes: {pendientes}", parent=self)
        except Exception as err:
            self.lbl_estado.config(text="● Sin conexión con el servidor Flask", fg="#DC2626")
            if alerta:
                messagebox.showerror("Error de conexión", f"No hay conexión con Flask:\n{err}", parent=self)


if __name__ == "__main__":
    FrmPrincipal().mainloop()