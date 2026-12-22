"""User-friendly, offline profile manager. Never sends email."""
import json
import re
import tkinter as tk
from tkinter import ttk, messagebox
from . import rich_text


def open_manager(initial_folder, profile_dir, validate_settings, atomic_write, locked=False, project_name=None, registry=None):
    root = tk.Tk()
    root.title(f'{project_name} | Configuración de correo' if project_name else 'Finance Email Service | Configuración')
    root.geometry('900x700')
    root.minsize(620, 560)
    root.configure(bg='#f3f6fa')
    style = ttk.Style(root)
    if 'clam' in style.theme_names():
        style.theme_use('clam')
    style.configure('TButton', padding=7)
    style.configure('TLabel', padding=3)
    style.configure('Header.TLabel', font=('Segoe UI', 16, 'bold'))
    style.configure('TNotebook.Tab', padding=(16, 9))
    container = ttk.Frame(root, padding=18)
    container.pack(fill='both', expand=True)
    ttk.Label(container, text='Configuración de correos', style='Header.TLabel').pack(anchor='w')
    ttk.Label(container, text='Administra destinatarios y mensajes sin modificar archivos. Guardar nunca envía correos.').pack(anchor='w', pady=(0, 12))
    toolbar = ttk.Frame(container)
    toolbar.pack(fill='x', pady=(0, 10))
    ttk.Label(toolbar, text='Perfil:').pack(side='left')
    profile = tk.StringVar(value=initial_folder.name)
    combo = ttk.Combobox(toolbar, textvariable=profile, width=30)
    combo.pack(side='left', padx=8)
    def profiles():
        parent = initial_folder.parent
        return sorted(p.name for p in parent.iterdir() if p.is_dir()) if parent.exists() else []
    def refresh():
        combo['values'] = profiles()
    refresh()
    if locked:
        combo.configure(state='disabled')
    # Reserve the bottom action area BEFORE allocating expandable tab space.
    footer = ttk.Frame(container)
    footer.pack(side='bottom', fill='x', pady=(8, 0))
    notebook = ttk.Notebook(container)
    notebook.pack(side='top', fill='both', expand=True)
    people = ttk.Frame(notebook, padding=14)
    content = ttk.Frame(notebook, padding=14)
    preview = ttk.Frame(notebook, padding=14)
    notebook.add(people, text='Destinatarios')
    notebook.add(content, text='Mensaje')
    notebook.add(preview, text='Vista previa')
    inputs = {}
    for i, (key, label) in enumerate([('sender','Cuenta remitente'),('to','Para (separa con ; o ,)'),('cc','CC (opcional)'),('bcc','CCO / BCC (opcional)')]):
        ttk.Label(people, text=label).grid(row=i*2, column=0, sticky='w')
        widget = ttk.Entry(people)
        widget.grid(row=i*2+1, column=0, sticky='ew', pady=(0, 15))
        inputs[key] = widget
    people.columnconfigure(0, weight=1)
    ttk.Label(content, text='Asunto').pack(anchor='w')
    subject = ttk.Entry(content)
    subject.pack(fill='x', pady=(0, 14))
    ttk.Label(content, text='Cuerpo del mensaje').pack(anchor='w')
    body = tk.Text(content, height=8, wrap='word', undo=True)
    body.pack(fill='both', expand=True)
    for style, options in [('bold',{'weight':'bold'}),('italic',{'slant':'italic'}),('underline',{'underline':1})]:
        from tkinter import font as tkfont
        font=tkfont.Font(body,body.cget('font'))
        font.configure(**options)
        body.tag_configure(style,font=font)
    formatbar=ttk.Frame(content)
    formatbar.pack(before=body,fill='x',pady=4)
    def toggle_style(style):
        try:
            first,last=body.index('sel.first'),body.index('sel.last')
        except tk.TclError:
            return
        if style in body.tag_names(first):
            body.tag_remove(style,first,last)
        else:
            body.tag_add(style,first,last)
        body.focus_set()
    for label, style in [('B','bold'),('I','italic'),('U','underline')]:
        ttk.Button(formatbar,text=label,width=4,command=lambda s=style:toggle_style(s)).pack(side='left',padx=2)
    ttk.Label(content, text='Variables disponibles para este proceso:').pack(anchor='w', pady=(10, 2))
    variables_frame = ttk.Frame(content)
    variables_frame.pack(fill='x')
    variable_list = tk.Listbox(variables_frame, height=3, exportselection=False)
    variable_list.pack(side='left', fill='x', expand=True)
    variable_help = ttk.Label(content, text='Selecciona una variable para ver su descripción.', wraplength=680)
    variable_help.pack(anchor='w', pady=5)
    names = list(registry or {})
    for name in names:
        variable_list.insert('end', '{' + name + '}')
    def selected_variable(event=None):
        selection = variable_list.curselection()
        if not selection:
            return None
        name = names[selection[0]]
        meta = registry[name]
        variable_help.configure(text=f"{meta['description']} | Ejemplo: {meta['example']}")
        return name
    variable_list.bind('<<ListboxSelect>>', selected_variable)
    def insert_variable():
        name = selected_variable()
        if not name:
            return
        body.insert('insert', '{' + name + '}')
        body.focus_set()
    ttk.Button(variables_frame, text='Insertar variable', command=insert_variable).pack(side='left', padx=8)
    if registry is None:
        variable_help.configure(text='Este proyecto todavía no proporciona un catálogo de variables.')
    preview_box = tk.Text(preview, wrap='word', state='disabled')
    preview_box.pack(fill='both', expand=True)
    status = tk.StringVar(value='Selecciona un perfil o crea uno nuevo.')
    ttk.Label(footer, textvariable=status).pack(anchor='w', pady=(0, 6))
    def folder():
        return profile_dir(profile.get().strip())
    def addresses(key):
        return list(dict.fromkeys(x.strip() for x in re.split(r'[;,\n]+', inputs[key].get()) if x.strip()))
    def values():
        return {'sender':inputs['sender'].get().strip(), 'to':addresses('to'), 'cc':addresses('cc'), 'bcc':addresses('bcc')}, subject.get().strip(), body.get('1.0','end-1c')
    def set_entry(widget, text):
        widget.delete(0, 'end')
        widget.insert(0, text)
    def load():
        try:
            path = folder()
            cfg = json.loads((path/'email_config.json').read_text(encoding='utf-8'))
            subj = (path/'subject.txt').read_text(encoding='utf-8').strip()
            msg = (path/'body.txt').read_text(encoding='utf-8')
            for key, widget in inputs.items():
                value = cfg.get(key, '' if key == 'sender' else [])
                set_entry(widget, '; '.join(value) if isinstance(value, list) else value)
            set_entry(subject, subj)
            rich_file=path/'body_rich.json'
            if rich_file.exists():
                runs=rich_text.load(rich_file)
                if rich_text.plain(runs)!=msg:
                    raise ValueError('Rich and plain message copies differ. No changes made.')
                rich_text.insert(body,runs)
            else:
                body.delete('1.0','end')
                body.insert('1.0', msg)
            status.set(f'Perfil cargado: {path.name}')
        except FileNotFoundError:
            clear_fields()
            status.set('Perfil nuevo: completa los campos y guarda.')
        except Exception as exc:
            messagebox.showerror('Error al cargar', str(exc), parent=root)
    def clear_fields():
        for widget in inputs.values():
            widget.delete(0, 'end')
        subject.delete(0,'end')
        body.delete('1.0','end')
    def create():
        name = profile.get().strip()
        try:
            path = profile_dir(name)
            if (path/'email_config.json').exists():
                messagebox.showwarning('Perfil existente', 'Este perfil ya existe. Selecciónalo para editarlo.', parent=root)
                return
            clear_fields()
            status.set(f'Nuevo perfil: {name}')
            notebook.select(people)
        except Exception as exc:
            messagebox.showerror('Nombre inválido', str(exc), parent=root)
    def show_preview():
        try:
            cfg, subj, msg = values()
            validate_settings(cfg['sender'],cfg['to'],cfg['cc'],cfg['bcc'],subj,msg)
            from .variables import validate_templates
            validate_templates(subj, msg, registry)
            text = (f"DE: {cfg['sender']}\nPARA: {'; '.join(cfg['to'])}\nCC: {'; '.join(cfg['cc'])}\nBCC: {len(cfg['bcc'])} destinatario(s) ocultos\n\nASUNTO: {subj}\n\n{msg}")
            preview_box.configure(state='normal')
            preview_box.delete('1.0','end')
            preview_box.insert('1.0',text)
            prefix=len(text)-len(msg)
            for tag in rich_text.STYLES:
                preview_box.tag_configure(tag,font=body.tag_cget(tag,'font'))
                positions=list(body.tag_ranges(tag))
                for j in range(0,len(positions),2):
                    start=prefix+len(body.get('1.0',positions[j]))
                    end=prefix+len(body.get('1.0',positions[j+1]))
                    preview_box.tag_add(tag,f'1.0+{start}c',f'1.0+{end}c')
            preview_box.configure(state='disabled')
            notebook.select(preview)
            status.set('Vista previa local. No se envió ningún correo.')
        except Exception as exc:
            messagebox.showerror('Validación',str(exc),parent=root)
    def save():
        try:
            cfg, subj, msg = values()
            validate_settings(cfg['sender'],cfg['to'],cfg['cc'],cfg['bcc'],subj,msg)
            from .variables import validate_templates
            validate_templates(subj, msg, registry)
            path = folder()
            cfg['schema_version'] = 1
            atomic_write(path/'subject.txt',subj+'\n')
            runs=rich_text.extract(body)
            atomic_write(path/'body.txt',msg)
            atomic_write(path/'body_rich.json',rich_text.serialize(runs))
            atomic_write(path/'email_config.json',json.dumps(cfg,indent=2,ensure_ascii=False)+'\n')
            refresh()
            status.set(f'Guardado: {path.name}. No se envió ningún correo.')
            messagebox.showinfo('Configuración guardada','Perfil guardado correctamente. No se envió ningún correo.',parent=root)
        except Exception as exc:
            messagebox.showerror('No se pudo guardar',str(exc),parent=root)
    if not locked:
        ttk.Button(toolbar,text='Abrir perfil',command=load).pack(side='left',padx=4)
        ttk.Button(toolbar,text='Nuevo',command=create).pack(side='left',padx=4)
    buttons = ttk.Frame(footer)
    buttons.pack(fill='x')
    ttk.Button(buttons,text='Vista previa',command=show_preview).pack(side='left')
    ttk.Button(buttons,text='Guardar configuración',command=save).pack(side='right')
    ttk.Button(buttons,text='Cerrar',command=root.destroy).pack(side='right',padx=8)
    load()
    root.mainloop()
    return all((initial_folder/name).is_file() for name in ('email_config.json','subject.txt','body.txt'))
