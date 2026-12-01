"""Monitor de seis LM35 y un DHT11. Ejecutar: python3 monitor.py."""
import math
import queue
import threading
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import serial
from serial.tools import list_ports
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib import colormaps
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
resultado_paso_1 = []
resultado_paso_1.append('fecha_hora')
resultado_paso_1.append('tiempo_s')
resultado_paso_1.append('arduino_ms')
resultado_paso_1.append('ventana_adc_ms')
resultado_paso_2 = []
for i in range(1, 7):
    resultado_paso_2.append('nodo_%s_C' % (i,))
resultado_paso_1.extend(resultado_paso_2)
resultado_paso_1.append('T_ambiente_C')
resultado_paso_1.append('estado_dht')
COLUMNS = resultado_paso_1

def parse_sample(line):
    parts = line.split(',')
    if len(parts) != 11 or parts[0] != 'DATA':
        raise ValueError('Trama no reconocida')
    stamp, window = (int(parts[1]), int(parts[2]))
    resultado_paso_3 = []
    for x in parts[3:10]:
        resultado_paso_3.append(float(x))
    values = resultado_paso_3
    resultado_paso_4 = []
    for x in values[:6]:
        resultado_paso_4.append(math.isfinite(x))
    if stamp < 0 or window < 0 or (not all(iter(resultado_paso_4))):
        raise ValueError('Valores ADC invalidos')
    if parts[10] not in ('OK', 'ERROR'):
        raise ValueError('Estado DHT invalido')
    if parts[10] == 'OK' and (not math.isfinite(values[6])):
        raise ValueError('Temperatura ambiente invalida')
    return (stamp, window, values, parts[10])


def printf(formato, *valores):
    print(formato % valores, end="")


def fprintf(archivo, formato, *valores):
    archivo.write(formato % valores)


class Monitor:

    def __init__(self, root):
        self.root = root
        self.rows = []
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.worker = None
        self.dirty = False
        self.closing = False
        self.reset_at = None
        root.title('Temperaturas de la barra — Arduino Uno')
        root.geometry('1150x760')
        controls = ttk.Frame(root, padding=12)
        controls.pack(fill='x')
        ttk.Label(controls, text='Puerto:').grid(row=0, column=0)
        self.port = ttk.Combobox(controls, width=28)
        self.port.grid(row=0, column=1, padx=5)
        self.refresh_button = ttk.Button(controls, text='Actualizar', command=self.refresh)
        self.refresh_button.grid(row=0, column=2)
        ttk.Label(controls, text='Intervalo (s, mínimo 2):').grid(row=0, column=3, padx=8)
        self.interval = ttk.Entry(controls, width=10)
        self.interval.insert(0, '2')
        self.interval.grid(row=0, column=4)
        self.start_button = ttk.Button(controls, text='Iniciar', command=self.start)
        self.start_button.grid(row=1, column=0, pady=10)
        self.stop_button = ttk.Button(controls, text='Finalizar', command=self.finish, state='disabled')
        self.stop_button.grid(row=1, column=1)
        ttk.Button(controls, text='Guardar .txt', command=self.save).grid(row=1, column=2)
        ttk.Button(controls, text='Reiniciar medidas', command=self.reset_measurements).grid(row=1, column=3)
        self.status = tk.StringVar(value='Sin iniciar')
        ttk.Label(root, textvariable=self.status, padding=8).pack(fill='x')
        cards = ttk.Frame(root, padding=10)
        cards.pack(fill='x')
        resultado_paso_5 = []
        for _ in range(7):
            resultado_paso_5.append(tk.BooleanVar(value=True))
        self.enabled = resultado_paso_5
        self.temperatures = []
        resultado_paso_6 = []
        for i in range(1, 7):
            resultado_paso_6.append('Nodo %s (A%s)' % (i, i - 1))
        for i, name in enumerate(resultado_paso_6 + ['T_ambiente (D8)']):
            card = ttk.LabelFrame(cards, text=name, padding=8)
            card.grid(row=0, column=i, padx=3, sticky='ew')
            cards.columnconfigure(i, weight=1)
            value = tk.StringVar(value='— °C')
            ttk.Label(card, textvariable=value, font=('', 15)).pack()
            self.temperatures.append(value)
            ttk.Checkbutton(card, text='Habilitado', variable=self.enabled[i], command=self.channels_changed).pack()
        views = ttk.Frame(root, padding=(12, 4))
        views.pack(fill='x')
        ttk.Label(views, text='Vista:').pack(side='left', padx=(0, 10))
        self.view = tk.StringVar(value='datos')
        for label, mode in [('Datos en vivo', 'datos'), ('Temperatura vs. tiempo', 'tiempo'), ('Temperatura vs. nodos', 'nodos')]:
            ttk.Radiobutton(views, text=label, variable=self.view, value=mode, command=self.change_view).pack(side='left', padx=8)
        self.content = ttk.Frame(root)
        self.content.pack(fill='both', expand=True)
        frame = self.data_frame = ttk.Frame(self.content, padding=10)
        frame.pack(fill='both', expand=True)
        self.plot_frame = ttk.Frame(self.content)
        self.figure = Figure(figsize=(10, 4), dpi=100, layout='constrained')
        self.axes = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.plot_frame)
        self.canvas.get_tk_widget().pack(fill='both', expand=True)
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.plot_frame, pack_toolbar=False)
        self.toolbar.update()
        self.toolbar.pack(fill='x')
        resultado_paso_7 = []
        resultado_paso_7.append('t (s)')
        resultado_paso_8 = []
        for i in range(1, 7):
            resultado_paso_8.append('Nodo %s (°C)' % (i,))
        resultado_paso_7.extend(resultado_paso_8)
        resultado_paso_7.append('Ambiente (°C)')
        resultado_paso_7.append('DHT11')
        names = resultado_paso_7
        self.table = ttk.Treeview(frame, columns=names, show='headings')
        for name in names:
            self.table.heading(name, text=name)
            self.table.column(name, width=105, anchor='center')
        scroll = ttk.Scrollbar(frame, orient='vertical', command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')
        self.table_names = names
        self.refresh()
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(100, self.poll)

    def channels_changed(self):
        visible = [self.table_names[0]]
        resultado_paso_9 = []
        for i in range(7):
            if self.enabled[i].get():
                resultado_paso_9.append(self.table_names[i + 1])
        visible.extend(iter(resultado_paso_9))
        if self.enabled[6].get():
            visible.append(self.table_names[-1])
        self.table.configure(displaycolumns=visible)
        if self.rows:
            resultado_paso_10 = self.rows[-1][4:11]
        else:
            resultado_paso_10 = [float('nan')] * 7
        latest = resultado_paso_10
        for i, value in enumerate(latest):
            if math.isfinite(value):
                resultado_paso_11 = '%.2f °C' % (value,)
            else:
                if self.rows:
                    resultado_paso_12 = 'ERROR'
                else:
                    resultado_paso_12 = '— °C'
                resultado_paso_11 = resultado_paso_12
            text = resultado_paso_11
            if self.enabled[i].get():
                resultado_paso_13 = text
            else:
                resultado_paso_13 = 'Deshabilitado'
            self.temperatures[i].set(resultado_paso_13)
        self.redraw_plot()

    def clear_measurements(self):
        self.rows.clear()
        self.dirty = False
        self.table.delete(*self.table.get_children())
        self.channels_changed()

    def reset_measurements(self):
        if self.dirty:
            choice = messagebox.askyesnocancel('Reiniciar medidas', '¿Guardar los datos antes de reiniciar?\nSí: guardar y reiniciar. No: borrar y reiniciar. Cancelar: continuar.')
            if choice is None or (choice and (not self.save())):
                return
        self.reset_at = time.monotonic()
        self.clear_measurements()
        if self.worker is not None:
            resultado_paso_14 = 'La adquisición continúa.'
        else:
            resultado_paso_14 = 'Presioná Iniciar para medir.'
        self.status.set('Medidas reiniciadas; tiempo desde cero. ' + resultado_paso_14)

    def change_view(self):
        self.data_frame.pack_forget()
        self.plot_frame.pack_forget()
        if self.view.get() == 'datos':
            self.data_frame.pack(fill='both', expand=True)
        else:
            self.plot_frame.pack(fill='both', expand=True)
            self.redraw_plot()

    def redraw_plot(self):
        if self.view.get() == 'datos':
            return
        self.figure.clear()
        ax = self.axes = self.figure.add_subplot(111)
        ax.set_ylabel('Temperatura (°C)')
        ax.grid(True, alpha=0.3)
        if self.view.get() == 'tiempo':
            ax.set_title('Evolución de los nodos y del ambiente')
            ax.set_xlabel('Tiempo desde el inicio (s)')
            resultado_paso_15 = []
            for row in self.rows:
                resultado_paso_15.append(float(row[1]))
            times = resultado_paso_15
            for i in range(7):
                if not self.enabled[i].get():
                    continue
                resultado_paso_16 = []
                for row in self.rows:
                    resultado_paso_16.append(row[4 + i])
                if i < 6:
                    resultado_paso_17 = 'Nodo %s' % (i + 1,)
                else:
                    resultado_paso_17 = 'T_ambiente'
                if i < 6:
                    resultado_paso_18 = '-'
                else:
                    resultado_paso_18 = '--'
                if len(times) < 100:
                    resultado_paso_19 = '.'
                else:
                    resultado_paso_19 = None
                ax.plot(times, resultado_paso_16, label=resultado_paso_17, linestyle=resultado_paso_18, marker=resultado_paso_19, color=colormaps['tab10'](i))
            if ax.lines:
                ax.legend(loc='best', ncols=2)
        else:
            ax.set_title('Perfil de la barra: una curva por instante medido')
            ax.set_xlabel('Nodo (orden A0 → A5; no representa distancia física)')
            ax.set_xticks(range(1, 7))
            ax.set_xlim(0.8, 6.2)
            if self.rows:
                resultado_paso_20 = []
                for row in self.rows:
                    resultado_paso_20.append(float(row[1]))
                times = resultado_paso_20
                if times[-1] > times[0]:
                    resultado_paso_21 = times[-1]
                else:
                    resultado_paso_21 = times[0] + 1
                norm = Normalize(vmin=times[0], vmax=resultado_paso_21)
                cmap = colormaps['viridis']

                def profile(row):
                    resultado_paso_22 = []
                    for i in range(6):
                        if self.enabled[i].get():
                            resultado_paso_23 = row[4 + i]
                        else:
                            resultado_paso_23 = float('nan')
                        resultado_paso_22.append(resultado_paso_23)
                    return resultado_paso_22
                for row, instant in zip(self.rows, times):
                    ax.plot(range(1, 7), profile(row), color=cmap(norm(instant)), marker='.', linewidth=1, alpha=0.65)
                ax.plot(range(1, 7), profile(self.rows[-1]), color='crimson', marker='o', linewidth=2, label='Último perfil: t = %.2f s' % (times[-1],))
                ambient = self.rows[-1][10]
                if self.enabled[6].get() and math.isfinite(ambient):
                    ax.axhline(ambient, color='gray', linestyle='--', label='T_ambiente actual: %.2f °C' % (ambient,))
                self.figure.colorbar(ScalarMappable(norm=norm, cmap=cmap), ax=ax, label='Instante de medición (s)')
                ax.legend(loc='best')
        if not self.rows:
            ax.text(0.5, 0.5, 'Esperando mediciones…', transform=ax.transAxes, ha='center', va='center')
        self.toolbar.update()
        self.canvas.draw_idle()

    def refresh(self):
        resultado_paso_24 = []
        for p in list_ports.comports():
            resultado_paso_24.append(p.device)
        ports = resultado_paso_24
        self.port['values'] = ports
        if self.port.get() not in ports:
            resultado_paso_25 = []
            for p in ports:
                if 'usb' in p.lower():
                    resultado_paso_25.append(p)
            preferred = next(iter(resultado_paso_25), '')
            if ports:
                resultado_paso_26 = ports[0]
            else:
                resultado_paso_26 = ''
            self.port.set(preferred or resultado_paso_26)

    def start(self):
        try:
            seconds = float(self.interval.get().replace(',', '.'))
            if not math.isfinite(seconds) or not 2 <= seconds <= 86400:
                raise ValueError
        except ValueError:
            messagebox.showerror('Intervalo', 'Ingresá un intervalo entre 2 y 86400 segundos.')
            return
        if not self.port.get().strip():
            messagebox.showerror('Puerto', 'Seleccioná el puerto del Arduino.')
            return
        if self.dirty and (not messagebox.askyesno('Nueva medición', 'Hay datos sin guardar. ¿Descartarlos e iniciar otra medición?')):
            return
        self.reset_at = None
        self.clear_measurements()
        self.stop.clear()
        for widget in (self.start_button, self.port, self.interval, self.refresh_button):
            widget.configure(state='disabled')
        self.stop_button.configure(state='normal')
        self.status.set('Conectando; esperando el reinicio del Arduino…')
        self.worker = threading.Thread(target=self.acquire, args=(self.port.get(), round(seconds * 1000)), daemon=True)
        self.worker.start()

    def acquire(self, port, interval):
        """ENTRADA: puerto e intervalo. PROCESO: recibir. SALIDA: cola de muestras."""
        try:
            with serial.Serial(port, 115200, timeout=0.3, write_timeout=1) as connection:
                try:
                    if self.stop.wait(2.5):
                        return
                    connection.reset_input_buffer()
                    connection.write(('START,%s\n' % (interval,)).encode('ascii'))
                    deadline = time.monotonic() + 4
                    while not self.stop.is_set():
                        line = connection.readline().decode('ascii', errors='replace').strip()
                        if line == 'STARTED':
                            break
                        if time.monotonic() > deadline:
                            raise RuntimeError('Sin respuesta STARTED. Verificá el sketch y cerrá el monitor serie del IDE.')
                    if self.stop.is_set():
                        return
                    start = time.monotonic()
                    last = start
                    self.events.put(('status', 'Midiendo…'))
                    while not self.stop.is_set():
                        line = connection.readline().decode('ascii', errors='replace').strip()
                        if line.startswith('DATA,'):
                            sample = parse_sample(line)
                            now = time.monotonic()
                            self.events.put(('sample', (datetime.now().isoformat(timespec='milliseconds'), now - start, sample, now)))
                            last = now
                        elif line == 'READY':
                            raise RuntimeError('El Arduino se reinició durante la adquisición.')
                        if time.monotonic() - last > interval / 1000 + 5:
                            raise RuntimeError('No llegan mediciones. Revisá la conexión USB.')
                finally:
                    if connection.is_open:
                        connection.write(b'STOP\n')
        except Exception as error:
            self.events.put(('error', str(error)))
        finally:
            self.events.put(('done', None))

    def finish(self):
        self.stop.set()
        self.stop_button.configure(state='disabled')
        self.status.set('Finalizando…')

    def poll(self):
        """Leer la cola, actualizar los datos y después actualizar la vista elegida."""
        new_samples = False
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == 'sample':
                    date, elapsed, (stamp, window, values, state), received = payload
                    if self.reset_at is not None:
                        if received < self.reset_at:
                            continue
                        elapsed = received - self.reset_at
                    resultado_paso_27 = []
                    resultado_paso_27.append(date)
                    resultado_paso_27.append('%.3f' % (elapsed,))
                    resultado_paso_27.append(stamp)
                    resultado_paso_27.append(window)
                    resultado_paso_27.extend(values)
                    resultado_paso_27.append(state)
                    self.rows.append(resultado_paso_27)
                    self.dirty = True
                    new_samples = True
                    resultado_paso_28 = []
                    for v in values:
                        if math.isfinite(v):
                            resultado_paso_29 = '%.2f' % (v,)
                        else:
                            resultado_paso_29 = 'ERROR'
                        resultado_paso_28.append(resultado_paso_29)
                    display = resultado_paso_28
                    for i, (variable, value) in enumerate(zip(self.temperatures, display)):
                        if value != 'ERROR':
                            resultado_paso_30 = '%s °C' % (value,)
                        else:
                            resultado_paso_30 = 'ERROR'
                        text = resultado_paso_30
                        if self.enabled[i].get():
                            resultado_paso_31 = text
                        else:
                            resultado_paso_31 = 'Deshabilitado'
                        variable.set(resultado_paso_31)
                    resultado_paso_32 = []
                    resultado_paso_32.append('%.2f' % (elapsed,))
                    resultado_paso_32.extend(display)
                    resultado_paso_32.append(state)
                    self.table.insert('', 'end', values=resultado_paso_32)
                    children = self.table.get_children()
                    if len(children) > 500:
                        self.table.delete(children[0])
                    self.table.yview_moveto(1)
                    self.status.set('Muestras: %s | Ventana ADC: %s ms | DHT11: %s' % (len(self.rows), window, state))
                elif kind == 'status':
                    self.status.set(payload)
                elif kind == 'error':
                    messagebox.showerror('Adquisición', payload)
                elif kind == 'done':
                    self.worker = None
                    for widget in (self.start_button, self.interval, self.refresh_button):
                        widget.configure(state='normal')
                    self.port.configure(state='normal')
                    self.stop_button.configure(state='disabled')
                    self.status.set('Finalizado. %s muestras disponibles para guardar.' % (len(self.rows),))
        except queue.Empty:
            pass
        if new_samples:
            self.redraw_plot()
        if self.closing and self.worker is None:
            self.closing = False
            self.close()
            return
        self.root.after(100, self.poll)

    def save(self):
        """Elegir archivo TXT y escribir encabezado y filas, columna por columna."""
        if not self.rows:
            messagebox.showinfo('Guardar', 'Todavía no hay mediciones.')
            return False
        path = filedialog.asksaveasfilename(defaultextension='.txt', initialfile=datetime.now().strftime('temperaturas_%Y%m%d_%H%M%S.txt'), filetypes=[('Texto tabulado', '*.txt')])
        if not path:
            return False
        try:
            with open(path, 'w', encoding='utf-8', newline='') as output:
                for indice in range(len(COLUMNS)):
                    if indice > 0:
                        fprintf(output, '\t')
                    fprintf(output, '%s', COLUMNS[indice])
                fprintf(output, '\n')
                for fila in self.rows:
                    for indice in range(len(fila)):
                        if indice > 0:
                            fprintf(output, '\t')
                        fprintf(output, '%s', fila[indice])
                    fprintf(output, '\n')
        except OSError as error:
            messagebox.showerror('Guardar', str(error))
            return False
        self.dirty = False
        self.status.set('Guardadas %s muestras en %s' % (len(self.rows), path))
        return True

    def close(self):
        if self.worker is not None:
            self.closing = True
            self.finish()
            return
        if self.dirty:
            choice = messagebox.askyesnocancel('Salir', '¿Guardar las mediciones antes de salir?')
            if choice is None or (choice and (not self.save())):
                self.root.after(100, self.poll)
                return
        self.root.destroy()
if __name__ == '__main__':
    root = tk.Tk()
    Monitor(root)
    root.mainloop()
