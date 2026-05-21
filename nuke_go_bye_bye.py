# /storage/emulated/0/Fundamental_Fisycs_Spine.py
# ---------------------------------------------------------------------------
# Layer: MVC Unified Script (Model, View, Controller)
# Path: Root execution script for Pydroid3/Kivy environment.
# Purpose: Simulates a Bi-static Phased Array Network and Transmutation Drive.
#          Splits the diagnostic view between Array A (Density) and Array B (Shadow).
# Theme: "The Spine of Night" (Sanctuary-grade, blood red UI elements).
# Updates: Added tactical depth grids baked into the tensor arrays, and live 
#          Time To Impact (TTI) and Slant Range telemetry in the UI layer.
# ---------------------------------------------------------------------------

import os
from typing import Tuple, Any
import threading
import time
import numpy as np

# Kivy Configuration: Explicitly disables the auto-positioning fault in SDL2
from kivy.config import Config
Config.set('graphics', 'position', 'auto')
Config.set('graphics', 'resizable', '1')

# Core Kivy UI and graphics modules
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.graphics.texture import Texture
from kivy.graphics import Rectangle, Color
from kivy.clock import Clock
from kivy.core.window import Window


# ===========================================================================
# [A1] MODEL: Simulation Layer (Bi-static Array Dynamics & Telemetry)
# Path: In-memory class instantiation.
# ===========================================================================
class QuantumLatticeModel:
    """
    Model Layer: Handles all simulation array logic, isolating mathematics
    from the rendering thread. Implements two distinct arrays, TTI math, and grids.
    """
    def __init__(self, width: int = 150, height: int = 150) -> None:
        # Define microscopic grid dimensions
        self.width: int = width
        self.height: int = height
        
        # Physics Parameters (Derived from the Geometric Matrix)
        self.H_lat: float = 33.00  
        self.M_order: float = 0.017 
        
        # Tactical States: 0: SCANNING, 1: LOCKED, 2: ENGAGING
        self.tactical_state: int = 0 
        
        # Target Coordinates & Kinematics
        self.target_x: float = float(self.width // 2)
        self.target_y: float = float(self.height)
        self.time_step: float = 0.0
        self.velocity: float = 0.5 # Units per tick
        
        # Field Arrays (Float32 required for internal precision math)
        self.buffer_A: np.ndarray = np.zeros((self.height, self.width, 3), dtype=np.float32)
        self.buffer_B: np.ndarray = np.zeros((self.height, self.width, 3), dtype=np.float32)
        
        # Coordinate grid for fast vector math
        self.Y, self.X = np.ogrid[:self.height, :self.width]
        
        # Bake a static HUD grid mask (every 25 units) to avoid render thread blocking
        self.grid_mask: np.ndarray = (self.X % 25 == 0) | (self.Y % 25 == 0)
        
        # Array B baseline offset (simulate distance between the two terminals)
        self.array_b_offset_x: float = float(self.width * 2) 
        
        # Threading lock
        self.lock: threading.Lock = threading.Lock()
        self.run_simulation: bool = True

    def calculate_step(self) -> None:
        """
        Background Thread: Calculates the Bi-static phase cascade, telemetry, and targeting.
        """
        while self.run_simulation:
            with self.lock:
                self.time_step += 0.1
                
                # Update target trajectory (drifting downwards at self.velocity)
                if self.tactical_state < 2:
                    self.target_y -= self.velocity
                    if self.target_y < 0:
                        self.target_y = float(self.height) 
                        
                # Telemetry Math: Calculate distances for the grid
                dist_to_target = np.sqrt((self.X - self.target_x)**2 + (self.Y - self.target_y)**2)
                
                # --- ARRAY A: Radiological Structure & Density ---
                core_density = np.exp(-(dist_to_target**2) / 200.0)
                background_heat = np.random.normal(0, 0.1, (self.height, self.width))
                
                phi_a = np.clip(background_heat + core_density, 0.0, 1.0) 
                chi_a = np.clip(np.random.normal(0, 0.05, (self.height, self.width)) + (core_density*0.5), 0.0, 1.0)
                rho_a = np.zeros((self.height, self.width), dtype=np.float32)
                
                # --- ARRAY B: Signal-to-Noise Ratio (Interferometry) ---
                noise_b = np.random.rand(self.height, self.width).astype(np.float32)
                phi_b = noise_b.copy()
                chi_b = noise_b.copy() * 0.8
                rho_b = np.zeros((self.height, self.width), dtype=np.float32)
                
                if self.tactical_state >= 1:
                    shadow_mask = 1.0 - np.exp(-(dist_to_target**2) / 100.0)
                    phi_b *= shadow_mask
                    chi_b *= shadow_mask
                
                # --- CYCLOTRON ENGAGEMENT: The Screw Attack ---
                if self.tactical_state == 2:
                    angle = np.arctan2(self.Y - self.target_y, self.X - self.target_x)
                    spiral = np.sin(angle * 6 - self.time_step * 2) * np.exp(-dist_to_target / 40.0)
                    spiral_mask = np.clip(spiral, 0.0, 1.0)
                    
                    decay_factor = 0.561 * 0.5
                    
                    rho_a = np.clip(rho_a + (spiral_mask * decay_factor * 2), 0.0, 1.0)
                    phi_a = np.clip(phi_a - spiral_mask, 0.0, 1.0)
                    chi_a = np.clip(chi_a - spiral_mask, 0.0, 1.0)
                    
                    rho_b = np.clip(rho_b + (spiral_mask * decay_factor * 2), 0.0, 1.0)
                    phi_b = np.clip(phi_b - spiral_mask, 0.0, 1.0)
                    chi_b = np.clip(chi_b - spiral_mask, 0.0, 1.0)
                    
                    self.H_lat = max(15.10, self.H_lat - 0.5)
                    self.M_order = 1.0

                # Map logic arrays to the final RGB memory buffers
                self.buffer_A[..., 0] = phi_a
                self.buffer_A[..., 1] = chi_a
                self.buffer_A[..., 2] = rho_a
                
                self.buffer_B[..., 0] = phi_b
                self.buffer_B[..., 1] = chi_b
                self.buffer_B[..., 2] = rho_b
                
                # Apply Tactical Distance Grid directly to RGB channels (Zero extra UI widgets)
                # Faint red/charcoal grid for Array A
                self.buffer_A[self.grid_mask] = [0.2, 0.0, 0.0]
                # Faint olive/charcoal grid for Array B
                self.buffer_B[self.grid_mask] = [0.15, 0.15, 0.0]

            time.sleep(0.016) 

    def set_tactical_state(self, state: int) -> None:
        """Controller hook: Transitions between scanning, locked, and engaging."""
        with self.lock:
            self.tactical_state = state
            if state == 0:
                self.H_lat = 33.00
                self.M_order = 0.017
                self.target_y = float(self.height) 

    def get_texture_data(self) -> Tuple[bytes, bytes]:
        """Memory Transfer: Converts Float32 RGB buffers to UInt8 bytes for Kivy."""
        with self.lock:
            return (self.buffer_A * 255).astype(np.uint8).tobytes(), \
                   (self.buffer_B * 255).astype(np.uint8).tobytes()

    def get_diagnostics(self) -> Tuple[float, float, int, float, float, float]:
        """Diagnostic Hook: Calculates and returns live telemetry."""
        with self.lock:
            # Kinematics: 60 ticks per second at self.velocity
            tti = max(0.0, self.target_y / (self.velocity * 60.0))
            
            # Array A Depth is just vertical altitude
            depth_a = max(0.0, self.target_y * 10.0) # Scaled arbitrarily to represent km
            
            # Array B uses Pythagorean slant range due to baseline offset
            dx_b = abs(self.target_x - (-self.array_b_offset_x))
            slant_range_b = np.sqrt(dx_b**2 + self.target_y**2) * 10.0
            
            return self.H_lat, self.M_order, self.tactical_state, tti, depth_a, slant_range_b


# ===========================================================================
# [B1] VIEW: Rendering Layer (High-Performance Canvas GPU Batching)
# Path: In-memory Kivy canvas instructions.
# ===========================================================================
class LatticeVisualizer(Widget):
    """
    View Layer: Handles the Kivy canvas. Strictly independent from the Model.
    Designed to be instantiated twice for split-screen monitoring.
    """
    def __init__(self, tex_width: int, tex_height: int, **kwargs: Any) -> None:
        super(LatticeVisualizer, self).__init__(**kwargs)
        
        self.tex: Texture = Texture.create(size=(tex_width, tex_height), colorfmt='rgb')
        self.tex.mag_filter = 'nearest' 
        
        with self.canvas:
            Color(1, 1, 1, 1) 
            self.rect = Rectangle(texture=self.tex, pos=self.pos, size=self.size)
            
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, instance: Any, value: Any) -> None:
        """Callback: Maintains visual bounds upon screen resize."""
        self.rect.pos = self.pos
        self.rect.size = self.size

    def update_texture(self, tex_data: bytes) -> None:
        """Blits the specific byte array from the Model to this widget's GPU texture."""
        self.tex.blit_buffer(tex_data, colorfmt='rgb', bufferfmt='ubyte')
        self.canvas.ask_update()


# ===========================================================================
# [C1] CONTROLLER: UI Layer (Screen Management and Interaction)
# Path: Primary UI class loaded by the App execution.
# ===========================================================================
class MatrixScreen(Screen):
    """
    Controller Layer: Houses the split-screen Bi-static simulation, analytics,
    and interaction controls based on 'The Spine of Night' aesthetic.
    """
    def __init__(self, **kwargs: Any) -> None:
        super(MatrixScreen, self).__init__(**kwargs)
        
        self.model: QuantumLatticeModel = QuantumLatticeModel(width=150, height=150)
        self.sim_thread: threading.Thread = threading.Thread(target=self.model.calculate_step, daemon=True)
        self.sim_thread.start()
        
        self.bg_color: Tuple[float, float, float, float] = (0.05, 0.05, 0.05, 1.0) 
        self.accent_red: Tuple[float, float, float, float] = (0.54, 0.01, 0.01, 1.0) 
        self.text_color: Tuple[float, float, float, float] = (0.9, 0.8, 0.8, 1.0)
        
        with self.canvas.before:
            Color(*self.bg_color)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        self.main_layout: BoxLayout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        self.title_label: Label = Label(
            text="[b]BI-STATIC PHASED ARRAY: TACTICAL INTERFEROMETRY[/b]", 
            markup=True, size_hint_y=0.1, color=self.accent_red, font_size='18sp'
        )
        self.main_layout.add_widget(self.title_label)
        
        # --- SPLIT SCREEN LAYOUT ---
        # Adjusted size_hint_y from 0.5 to 0.45 to make room for dense analytics
        self.split_layout: BoxLayout = BoxLayout(orientation='horizontal', size_hint_y=0.45, spacing=5)
        
        self.box_A: BoxLayout = BoxLayout(orientation='vertical')
        self.label_A: Label = Label(text="ARRAY A (Radiological Density)", size_hint_y=0.15, color=self.text_color)
        self.vis_A: LatticeVisualizer = LatticeVisualizer(tex_width=self.model.width, tex_height=self.model.height)
        self.box_A.add_widget(self.label_A)
        self.box_A.add_widget(self.vis_A)
        
        self.box_B: BoxLayout = BoxLayout(orientation='vertical')
        self.label_B: Label = Label(text="ARRAY B (Signal / Shadow)", size_hint_y=0.15, color=self.text_color)
        self.vis_B: LatticeVisualizer = LatticeVisualizer(tex_width=self.model.width, tex_height=self.model.height)
        self.box_B.add_widget(self.label_B)
        self.box_B.add_widget(self.vis_B)
        
        self.split_layout.add_widget(self.box_A)
        self.split_layout.add_widget(self.box_B)
        self.main_layout.add_widget(self.split_layout)
        
        # --- ANALYTICS & CONTROLS ---
        # Increased size_hint_y to 0.25 to prevent text overflow from new telemetry
        self.analytics_label: Label = Label(
            text="Initializing State Vectors...", 
            size_hint_y=0.25, color=self.text_color, halign='center', valign='middle', markup=True,
            font_size='13sp'
        )
        self.analytics_label.bind(size=self._update_text_size)
        self.main_layout.add_widget(self.analytics_label)
        
        self.btn_layout: BoxLayout = BoxLayout(orientation='horizontal', size_hint_y=0.15, spacing=10)
        
        self.btn_lock: Button = Button(
            text="ACQUIRE\nTARGET LOCK", bold=True,
            background_normal='', background_color=(0.4, 0.4, 0.4, 1.0), color=(1,1,1,1)
        )
        self.btn_lock.bind(on_press=self.trigger_lock)
        
        self.btn_engage: Button = Button(
            text="ENGAGE\nSCREW ATTACK", bold=True,
            background_normal='', background_color=self.accent_red, color=(1,1,1,1)
        )
        self.btn_engage.bind(on_press=self.trigger_engage)
        
        self.btn_reset: Button = Button(
            text="RESET\nSCANNERS", bold=True,
            background_normal='', background_color=(0.2, 0.2, 0.2, 1.0), color=(1,1,1,1)
        )
        self.btn_reset.bind(on_press=self.trigger_reset)
        
        self.btn_layout.add_widget(self.btn_lock)
        self.btn_layout.add_widget(self.btn_engage)
        self.btn_layout.add_widget(self.btn_reset)
        self.main_layout.add_widget(self.btn_layout)
        
        self.add_widget(self.main_layout)
        
        Clock.schedule_interval(self.update_displays, 1.0 / 60.0)
        Clock.schedule_interval(self.update_analytics, 1.0 / 10.0)

    def _update_bg(self, instance: Any, value: Any) -> None:
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

    def _update_text_size(self, instance: Label, value: Tuple[int, int]) -> None:
        instance.text_size = (instance.width, None)

    def update_displays(self, dt: float) -> None:
        data_a, data_b = self.model.get_texture_data()
        self.vis_A.update_texture(data_a)
        self.vis_B.update_texture(data_b)

    def trigger_lock(self, instance: Button) -> None:
        self.model.set_tactical_state(1)
        self.btn_lock.background_color = (0.8, 0.6, 0.1, 1.0) 

    def trigger_engage(self, instance: Button) -> None:
        self.model.set_tactical_state(2) 
        self.btn_engage.background_color = (0.1, 0.4, 0.8, 1.0) 
        self.btn_engage.text = "LEADEN\nTHE TOAD"

    def trigger_reset(self, instance: Button) -> None:
        self.model.set_tactical_state(0) 
        self.btn_lock.background_color = (0.4, 0.4, 0.4, 1.0)
        self.btn_engage.background_color = self.accent_red
        self.btn_engage.text = "ENGAGE\nSCREW ATTACK"

    def update_analytics(self, dt: float) -> None:
        """Async Polling: Fetches diagnostic data and kinematics from the Model."""
        h_lat, m_order, state, tti, alt_a, slant_b = self.model.get_diagnostics()
        
        if state == 0:
            status = "[color=#AA3333]SYSTEM STATUS: SCANNING (Awaiting Target)[/color]"
        elif state == 1:
            status = "[color=#DDAA22]SYSTEM STATUS: LOCKED (Interferometry Shadow Detected)[/color]"
        else:
            status = "[color=#55AAFF]SYSTEM STATUS: INERT STATE (Pb-206 Equivalent Achieved)[/color]"
            tti = 0.0 # TTI stops when target is pacified
            
        diag_text = (
            f"{status}\n"
            f"[color=#AAAAAA]Kinematics:[/color] TTI: {tti:.2f}s | ALT: {alt_a:.0f}km | SLANT: {slant_b:.0f}km\n"
            f"[color=#AAAAAA]SSDM Metrics:[/color] Ising Energy (H_lat): {h_lat:.2f} | Order Parameter (M): {m_order:.3f}\n"
            f"Array Vector: Bi-Static Mesh | Magnitude Transition: S_fi = 0.561"
        )
        self.analytics_label.text = diag_text


# ===========================================================================
# [D1] SYSTEM: Application Execution Pathway
# Path: Root entry point for Kivy framework.
# ===========================================================================
class MetatronFisycsApp(App):
    """Main application loop executing the ScreenManager architecture."""
    def build(self) -> ScreenManager:
        sm = ScreenManager()
        sm.add_widget(MatrixScreen(name='matrix_main'))
        return sm

if __name__ == '__main__':
    MetatronFisycsApp().run()