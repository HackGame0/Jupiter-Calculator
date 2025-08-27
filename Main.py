from skyfield.api import load, utc
import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from mpl_toolkits.mplot3d import Axes3D
import numpy as np
from datetime import datetime, timedelta

# === Skyfield Ephemeriden laden ===
eph = load('jup365.bsp')
ts = load.timescale()

# Jupiter und Monde
jupiter = eph['JUPITER']
moons = {
    "Io": eph['IO'],
    "Europa": eph['EUROPA'],
    "Ganymed": eph['GANYMEDE'],
    "Kallisto": eph['CALLISTO']
}
moon_colors = {"Io":"#ffcc00","Europa":"#00ccff","Ganymed":"#00ff00","Kallisto":"#ff00ff"}

# === GUI ===
root = tk.Tk()
root.title("Jupitermonde – Simulation")

# --- Steuerung ---
control_frame = tk.Frame(root)
control_frame.pack(pady=5)

time_label = tk.Label(control_frame, text="Simulationszeit:")
time_label.grid(row=0,column=0,padx=5)

time_entry = tk.Entry(control_frame, width=25)
time_entry.insert(0, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"))
time_entry.grid(row=0,column=1,padx=5)

is_paused = tk.BooleanVar(value=False)
def toggle_pause():
    is_paused.set(not is_paused.get())
    play_pause_btn.config(text="▶ Play" if is_paused.get() else "⏸ Pause")
play_pause_btn = tk.Button(control_frame,text="⏸ Pause",command=toggle_pause)
play_pause_btn.grid(row=0,column=2,padx=5)

speed_label = tk.Label(control_frame,text="Zeitraffer:")
speed_label.grid(row=0,column=3,padx=5)
speed_slider = tk.Scale(control_frame, from_=1, to=5000, orient="horizontal", length=200)
speed_slider.set(100)
speed_slider.grid(row=0,column=4,padx=5)

mode_var = tk.StringVar(value="echtzeit")
tk.Radiobutton(control_frame,text="Echtzeit",variable=mode_var,value="echtzeit").grid(row=1,column=0,columnspan=2)
tk.Radiobutton(control_frame,text="Manuell",variable=mode_var,value="manuell").grid(row=1,column=2,columnspan=2)

# --- Trail-Auswahl ---
trail_mode_2d = tk.StringVar(value="trail")  # options: "none", "trail", "orbit"
trail_mode_3d = tk.StringVar(value="trail")
trail_frame = tk.Frame(root)
trail_frame.pack(pady=5)
tk.Label(trail_frame, text="2D-Spur:").pack(side="left")
tk.Radiobutton(trail_frame, text="Keine", variable=trail_mode_2d, value="none").pack(side="left")
tk.Radiobutton(trail_frame, text="Trail", variable=trail_mode_2d, value="trail").pack(side="left")
tk.Radiobutton(trail_frame, text="Orbit", variable=trail_mode_2d, value="orbit").pack(side="left")

tk.Label(trail_frame, text="3D-Spur:").pack(side="left", padx=(20,0))
tk.Radiobutton(trail_frame, text="Keine", variable=trail_mode_3d, value="none").pack(side="left")
tk.Radiobutton(trail_frame, text="Trail", variable=trail_mode_3d, value="trail").pack(side="left")
tk.Radiobutton(trail_frame, text="Orbit", variable=trail_mode_3d, value="orbit").pack(side="left")

# --- Tabelle ---
columns=("Mond","X (km)","Y (km)","Z (km)")
tree=ttk.Treeview(root,columns=columns,show='headings')
for col in columns:
    tree.heading(col,text=col)
    tree.column(col,anchor="center",width=120)
tree.pack(padx=20,pady=10)

# --- 2D ---
orbit_window=tk.Toplevel(root)
orbit_window.title("2D Orbit")
canvas_size=650
canvas=tk.Canvas(orbit_window,width=canvas_size,height=canvas_size,bg="black")
canvas.pack()
center_x=center_y=canvas_size//2

# Zoom-Funktion
zoom_scale = 1.0
def zoom(event):
    global zoom_scale
    if getattr(event,'delta',0) > 0 or getattr(event,'num',0)==4:
        zoom_scale *= 1.2
    else:
        zoom_scale /= 1.2
    zoom_scale = max(0.1,min(zoom_scale,50))
canvas.bind("<MouseWheel>", zoom)          # Windows
canvas.bind("<Button-4>", lambda e: zoom(e))  # Linux scroll up
canvas.bind("<Button-5>", lambda e: zoom(e))  # Linux scroll down

# Trails in km speichern
moon_trails_real = {name: [] for name in moons.keys()}
max_trail_length = 300

# Orbitpunkte vorab berechnen (für ±7 Tage)
orbit_points = {}
def precompute_orbits():
    global orbit_points
    delta_minutes = 60  # jede Stunde
    total_steps = 7*24  # 7 Tage
    orbit_points = {name:[] for name in moons.keys()}
    base_time = datetime.utcnow().replace(tzinfo=utc)
    for step in range(-total_steps, total_steps):
        t = ts.from_datetime(base_time + timedelta(minutes=step*delta_minutes))
        for name, moon in moons.items():
            pos = moon.at(t).observe(jupiter).position.km
            orbit_points[name].append(pos)
precompute_orbits()

# --- 3D ---
fig=plt.figure(figsize=(6,6))
ax=fig.add_subplot(111,projection="3d")
fig.patch.set_facecolor("black")
ax.set_facecolor("black")

plot_window=tk.Toplevel(root)
plot_window.title("3D Orbit")
canvas3d=FigureCanvasTkAgg(fig,master=plot_window)
canvas3d.draw()
canvas3d.get_tk_widget().pack(fill=tk.BOTH,expand=True)

simulated_time = datetime.utcnow().replace(tzinfo=utc)
last_update_time = datetime.utcnow().replace(tzinfo=utc)

def update():
    global simulated_time, last_update_time

    now_real = datetime.utcnow().replace(tzinfo=utc)
    delta_real = (now_real - last_update_time).total_seconds()
    last_update_time = now_real

    if mode_var.get() == "echtzeit":
        simulated_time = now_real
    else:
        if not is_paused.get():
            speed = speed_slider.get()
            simulated_time += timedelta(seconds=delta_real * speed)
        if is_paused.get():
            try:
                manual_time = datetime.strptime(time_entry.get(), "%Y-%m-%d %H:%M:%S").replace(tzinfo=utc)
                simulated_time = manual_time
            except:
                pass

    now = ts.from_datetime(simulated_time)

    # Tabelle leeren
    for row in tree.get_children():
        tree.delete(row)
    canvas.delete("all")

    # Jupiter 2D
    jup_radius=10
    canvas.create_oval(center_x-jup_radius,center_y-jup_radius,
                       center_x+jup_radius,center_y+jup_radius,
                       fill="orange",outline="yellow")

    # 3D Plot
    ax.clear()
    ax.set_facecolor("black")
    ax.set_xlabel("X",color="white")
    ax.set_ylabel("Y",color="white")
    ax.set_zlabel("Z",color="white")
    ax.scatter(0,0,0,c="orange",s=120,label="Jupiter")

    coords_dict={}
    max_distance=1
    for name,moon in moons.items():
        rel_pos=moon.at(now).observe(jupiter).position.km
        coords=[round(c,2) for c in rel_pos]
        coords_dict[name]=coords
        distance=np.linalg.norm(coords[:2])
        if distance>max_distance: max_distance=distance

    scale = ((canvas_size*0.4)/max_distance) * zoom_scale
    scale_km_per_cm = round((1/scale)*10,0)
    canvas.create_text(canvas_size-100,canvas_size-20,text=f"1 cm ≈ {scale_km_per_cm:,.0f} km",fill="white",font=("Arial",10))

    mode2d = trail_mode_2d.get()
    mode3d = trail_mode_3d.get()

    for name, coords in coords_dict.items():
        tree.insert("", "end", values=(name,*coords))

        # --- 2D ---
        if mode2d=="trail":
            moon_trails_real[name].append((coords[0],coords[1]))
            if len(moon_trails_real[name])>max_trail_length:
                moon_trails_real[name].pop(0)
            points = moon_trails_real[name]
        elif mode2d=="orbit":
            points = [(p[0],p[1]) for p in orbit_points[name]]
        else:
            points = [(coords[0],coords[1])]

        pixel_points = [(center_x+px*scale, center_y+py*scale) for px,py in points]
        for i in range(1,len(pixel_points)):
            x1,y1 = pixel_points[i-1]
            x2,y2 = pixel_points[i]
            canvas.create_line(x1,y1,x2,y2,fill=moon_colors[name],width=1)
        x,y = pixel_points[-1]
        canvas.create_oval(x-5,y-5,x+5,y+5,fill=moon_colors[name],outline="white")
        canvas.create_text(x+10,y,text=name,fill=moon_colors[name],anchor="w")

        # --- 3D ---
        if mode3d=="trail":
            trail_points = np.array(moon_trails_real[name])
            if trail_points.shape[0]>1:
                ax.plot(trail_points[:,0],trail_points[:,1],np.zeros(len(trail_points)),color=moon_colors[name],linewidth=1)
        elif mode3d=="orbit":
            orbit_pts = np.array(orbit_points[name])
            ax.plot(orbit_pts[:,0],orbit_pts[:,1],orbit_pts[:,2],color=moon_colors[name],linewidth=1)

        if mode3d!="none":
            ax.scatter(coords[0],coords[1],coords[2],color=moon_colors[name],s=50,label=name)

    limit = max_distance*1.2
    ax.set_xlim(-limit,limit)
    ax.set_ylim(-limit,limit)
    ax.set_zlim(-limit,limit)
    ax.legend()
    canvas3d.draw()

    time_label.config(text=f"Simulationszeit: {simulated_time.strftime('%Y-%m-%d %H:%M:%S')} UTC")
    root.after(50,update)

update()
root.mainloop()
