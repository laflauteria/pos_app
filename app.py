
import streamlit as st
from datetime import datetime, date, time, timedelta
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import hmac
import math
import os
from decimal import Decimal, ROUND_HALF_UP
import altair as alt
import pandas as pd
import re
import unicodedata
import uuid

APP_TIMEZONE = ZoneInfo("America/Mexico_City")

def now_cdmx():
    return datetime.now(APP_TIMEZONE)

def today_cdmx():
    return now_cdmx().date()

st.set_page_config(
    page_title="La Flauteria - POS",
    page_icon="🌮",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================
# ARCHIVOS
# =========================

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

ORDERS_FILE = DATA_DIR / "pedidos.csv"
EXPENSES_FILE = DATA_DIR / "gastos_caja.csv"
CASH_CUTS_FILE = DATA_DIR / "cortes_caja.csv"
WASTE_FILE = DATA_DIR / "mermas_sobrantes.csv"
REQUISITIONS_FILE = DATA_DIR / "requisiciones_compras.csv"
ATTENDANCE_FILE = DATA_DIR / "checador_entradas.csv"
INTERNAL_FINAL_CONSUMPTION_FILE = DATA_DIR / "consumo_interno_productos_finales.csv"
INTERNAL_PREPARED_CONSUMPTION_FILE = DATA_DIR / "consumo_interno_preparados.csv"
PRODUCTION_FILE = DATA_DIR / "produccion_diaria.csv"
INVENTORY_FILE = DATA_DIR / "inventario.csv"
KYTE_RECIPE_FILE = DATA_DIR / "catalogo_gramajes_kyte.csv"
PRODUCTS_CONFIG_FILE = DATA_DIR / "config_productos.csv"
TEAM_CONFIG_FILE = DATA_DIR / "config_equipo.csv"
PRODUCT_VARIANTS_FILE = DATA_DIR / "config_variantes.csv"
PURCHASES_FILE = DATA_DIR / "compras_proveedores.csv"
PURCHASE_CATALOG_FILE = DATA_DIR / "catalogo_insumos_compras.csv"
PURCHASE_SUPPLIERS_FILE = DATA_DIR / "catalogo_proveedores_compras.csv"
RECIPE_COST_HISTORY_FILE = DATA_DIR / "costeo_recetas_historial.csv"
OWNER_FINANCE_FILE = DATA_DIR / "finanzas_propietario.csv"
OWNER_CASH_WITHDRAWALS_FILE = DATA_DIR / "retiros_caja_fuerte.csv"
FIDELITY_FILE = DATA_DIR / "visitas_fidelizacion.csv"
GSHEETS_CREDS_FILE = DATA_DIR / "google_service_account.json"
GSHEETS_CONFIG_FILE = DATA_DIR / "config_google_sheets.json"
CASH_CUTS_SHEET_URL = "https://docs.google.com/spreadsheets/d/1Nzg0R7ZSMpi06B1gJPfwIoNlCXCd26PO8duSrnfvlU0/edit?usp=sharing"
CASH_CUTS_WORKSHEET_NAME = "Cortes_Caja"
PRODUCTION_SHEET_URL = "https://docs.google.com/spreadsheets/d/1W_KzdEWaquXj-0AV18xDzjhVw-n_i9JaDlMo1rVbTO8/edit?usp=sharing"
PRODUCTION_WORKSHEET_NAME = "Produccion_Diaria"
COSTING_SHEET_URL = "https://docs.google.com/spreadsheets/d/1inF7En_fasyizTKvnNlDBfa-ivSX0f0kiM8hiVjWg8Q/edit"
COSTING_WORKSHEET_NAMES = {
    "receta": "Costeo_Recetas",
    "producto_final": "Costeo_Productos_Finales",
}
INVENTORY_WORKSHEET_NAME = "Inventario"
ATTENDANCE_SHEET_URL = "https://docs.google.com/spreadsheets/d/1WAaasr_NSsA-G2KYZqF11x9yoxVKQmISykfgj_5Ot3k/edit?usp=sharing"
ATTENDANCE_WORKSHEET_NAME = "Checador_Entradas"
FIDELITY_SHEET_URL = "https://docs.google.com/spreadsheets/d/1D9wTDrSNm2VzshVC2qiuVBUaCQwCT04b1Yn2i4qiDWI/edit?usp=sharing"
FIDELITY_WORKSHEET_NAME = "Fidelizacion"
INTERNAL_CONSUMPTION_SHEET_URL = "https://docs.google.com/spreadsheets/d/1nUO2DACkZsEGV7LokJv9b19Arvojyw6PE-y5NYMOxEQ/edit?usp=sharing"
INTERNAL_FINAL_CONSUMPTION_WORKSHEET_NAME = "Consumo_Productos_Finales"
INTERNAL_PREPARED_CONSUMPTION_WORKSHEET_NAME = "Consumo_Preparados"
KYTE_RECIPES_WORKSHEET_NAME = "Catalogo_Gramajes"
KYTE_SALES_FOLDER_ID = "18dQOmYOqzDQQj0kG1iusg6jdlzFL_jp2"
PURCHASE_EVIDENCE_FOLDER_ID = "1EtLLyt804IIhgxMkUTweYc5b04AQAjuG"
FIRST_SHIFT = "Mañana/Tarde"
SECOND_SHIFT = "Noche"
SHIFT_EVIDENCE_SLUGS = {
    FIRST_SHIFT: "primerturno",
    SECOND_SHIFT: "segundoturno",
}

ASSETS_DIR = Path("assets")
ASSETS_DIR.mkdir(exist_ok=True)
LOGO_FILE = ASSETS_DIR / "logo_flauteria.png"

ADMIN_CANCEL_PASSWORD = "LaFlauteria"

def normalize_shift(value):
    normalized = "" if value is None or pd.isna(value) else str(value).strip().casefold()
    if normalized in {"noche", "segundoturno", "segundo turno"}:
        return SECOND_SHIFT
    if normalized in {"", "mañana/tarde", "manana/tarde", "primerturno", "primer turno"}:
        return FIRST_SHIFT
    raise ValueError(f"Turno no reconocido: {value}")

def shifts_for_date(_value=None):
    return [FIRST_SHIFT, SECOND_SHIFT]

def shift_evidence_slug(turno):
    return SHIFT_EVIDENCE_SLUGS[normalize_shift(turno)]

DEFAULT_REQUISITION_ITEMS = [
    {"descripcion": "Pechuga de pollo", "gramaje": "kg", "medida": 0},
    {"descripcion": "Papa", "gramaje": "kg", "medida": 0},
    {"descripcion": "Chorizo", "gramaje": "unidad", "medida": 0},
    {"descripcion": "Carne de puerco", "gramaje": "kg", "medida": 0},
    {"descripcion": "Longaniza", "gramaje": "kg", "medida": 0},
    {"descripcion": "Queso Oaxaca", "gramaje": "kg", "medida": 0},
    {"descripcion": "Queso manchego", "gramaje": "kg", "medida": 0},
    {"descripcion": "Crema", "gramaje": "litro", "medida": 0},
    {"descripcion": "Lechuga", "gramaje": "pieza", "medida": 0},
    {"descripcion": "Cebolla", "gramaje": "kg", "medida": 0},
    {"descripcion": "Jitomate", "gramaje": "kg", "medida": 0},
    {"descripcion": "Tomate verde", "gramaje": "kg", "medida": 0},
    {"descripcion": "Chile", "gramaje": "kg", "medida": 0},
    {"descripcion": "Tortilla para flauta", "gramaje": "kg", "medida": 0},
    {"descripcion": "Bolillo", "gramaje": "pieza", "medida": 0},
    {"descripcion": "Manteca / aceite", "gramaje": "kg/litro", "medida": 0},
    {"descripcion": "Mango", "gramaje": "kg", "medida": 0},
    {"descripcion": "Fresa", "gramaje": "kg", "medida": 0},
    {"descripcion": "Pepino", "gramaje": "kg", "medida": 0},
    {"descripcion": "Limon", "gramaje": "kg", "medida": 0},
    {"descripcion": "Jamaica", "gramaje": "kg", "medida": 0},
    {"descripcion": "Tamarindo", "gramaje": "kg", "medida": 0},
    {"descripcion": "Horchata / concentrado", "gramaje": "kg/litro", "medida": 0},
    {"descripcion": "Azucar", "gramaje": "kg", "medida": 0},
    {"descripcion": "Hielo", "gramaje": "bolsa", "medida": 0},
    {"descripcion": "Coca Cola", "gramaje": "pieza", "medida": 0},
    {"descripcion": "Fanta", "gramaje": "pieza", "medida": 0},
    {"descripcion": "Sprite", "gramaje": "pieza", "medida": 0},
    {"descripcion": "Naranjada", "gramaje": "pieza", "medida": 0},
    {"descripcion": "Del Valle mango", "gramaje": "pieza", "medida": 0},
    {"descripcion": "Del Valle durazno", "gramaje": "pieza", "medida": 0},
]

# =========================
# CONFIGURACION DE MENU
# =========================

DEFAULT_EMPLEADOS = ["Daniela", "Judith R", "Ana", "Judith D", "Andrés", "Joice", "Laura"]
LEGACY_DEFAULT_EMPLEADOS = ["Admin", "Marylin", "Victor", "Naomi", "Daniela"]

WASTE_PRODUCTS = [
    "Salsa de flautas",
    "Salsa suiza",
    "Salsa de enchiladas",
    "Tortilla para flautas",
    "Tortilla normal",
    "Guiso de pollo",
    "Guiso de papa",
    "Guiso de cochinita",
    "Guiso de birria",
    "Guiso de tinga",
    "Otro",
]
WASTE_DEFAULT_UNITS = {
    "Salsa de flautas": "litros",
    "Salsa suiza": "litros",
    "Salsa de enchiladas": "litros",
    "Tortilla para flautas": "piezas",
    "Tortilla normal": "piezas",
    "Guiso de pollo": "kg",
    "Guiso de papa": "kg",
    "Guiso de cochinita": "kg",
    "Guiso de birria": "kg",
    "Guiso de tinga": "kg",
    "Otro": "kg",
}
WASTE_UNITS = ["kg", "g", "litros", "ml", "piezas", "bolsas", "unidades"]

PRODUCTION_ITEMS = [
    {"producto": "Birria", "unidad": "kg"},
    {"producto": "Pollo preparado", "unidad": "kg"},
    {"producto": "Totopos", "unidad": "kg"},
    {"producto": "Tinga", "unidad": "kg"},
    {"producto": "Papa con chorizo", "unidad": "kg"},
    {"producto": "Cochinita pibil", "unidad": "kg"},
    {"producto": "Salsa verde para flauta", "unidad": "litros"},
    {"producto": "Salsa suiza", "unidad": "litros"},
    {"producto": "Salsa para enchilada", "unidad": "litros"},
    {"producto": "Carne para enchiladas", "unidad": "kg"},
    {"producto": "Agua", "unidad": "litros"},
]

DEFAULT_KYTE_RECIPES = [
    {"producto_final": "Flauta de pollo", "insumo_preparado": "Pollo preparado", "cantidad_por_unidad": 55, "unidad_consumo": "g"},
    {"producto_final": "Flauta de pollo", "insumo_preparado": "Salsa verde para flauta", "cantidad_por_unidad": 70, "unidad_consumo": "ml"},
    {"producto_final": "Flauta de papa", "insumo_preparado": "Papa con chorizo", "cantidad_por_unidad": 55, "unidad_consumo": "g"},
    {"producto_final": "Flauta de papa", "insumo_preparado": "Salsa verde para flauta", "cantidad_por_unidad": 70, "unidad_consumo": "ml"},
    {"producto_final": "Flauta de cochinita", "insumo_preparado": "Cochinita pibil", "cantidad_por_unidad": 55, "unidad_consumo": "g"},
    {"producto_final": "Flauta de cochinita", "insumo_preparado": "Salsa verde para flauta", "cantidad_por_unidad": 70, "unidad_consumo": "ml"},
    {"producto_final": "Flauta de tinga", "insumo_preparado": "Tinga", "cantidad_por_unidad": 55, "unidad_consumo": "g"},
    {"producto_final": "Flauta de tinga", "insumo_preparado": "Salsa verde para flauta", "cantidad_por_unidad": 70, "unidad_consumo": "ml"},
    {"producto_final": "Flauta de queso", "insumo_preparado": "Queso Durangueño", "cantidad_por_unidad": 45, "unidad_consumo": "g"},
    {"producto_final": "Flauta de queso", "insumo_preparado": "Salsa verde para flauta", "cantidad_por_unidad": 70, "unidad_consumo": "ml"},
    {"producto_final": "Chilaquiles suizos", "insumo_preparado": "Totopos", "cantidad_por_unidad": 120, "unidad_consumo": "g"},
    {"producto_final": "Chilaquiles suizos", "insumo_preparado": "Pollo preparado", "cantidad_por_unidad": 80, "unidad_consumo": "g"},
    {"producto_final": "Chilaquiles suizos", "insumo_preparado": "Salsa suiza", "cantidad_por_unidad": 240, "unidad_consumo": "ml"},
    {"producto_final": "Chilaquiles suizos", "insumo_preparado": "Queso manchego", "cantidad_por_unidad": 35, "unidad_consumo": "g"},
    {"producto_final": "Torta de chilaquiles", "insumo_preparado": "Totopos", "cantidad_por_unidad": 90, "unidad_consumo": "g"},
    {"producto_final": "Torta de chilaquiles", "insumo_preparado": "Pollo preparado", "cantidad_por_unidad": 90, "unidad_consumo": "g"},
    {"producto_final": "Torta de chilaquiles", "insumo_preparado": "Salsa suiza", "cantidad_por_unidad": 200, "unidad_consumo": "ml"},
    {"producto_final": "Torta de chilaquiles", "insumo_preparado": "Queso manchego", "cantidad_por_unidad": 35, "unidad_consumo": "g"},
    {"producto_final": "Enchiladas suizas", "insumo_preparado": "Pollo preparado", "cantidad_por_unidad": 120, "unidad_consumo": "g"},
    {"producto_final": "Enchiladas suizas", "insumo_preparado": "Queso manchego", "cantidad_por_unidad": 35, "unidad_consumo": "g"},
    {"producto_final": "Birria", "insumo_preparado": "Birria", "cantidad_por_unidad": 40, "unidad_consumo": "g"},
    {"producto_final": "Quesabirrias", "insumo_preparado": "Birria", "cantidad_por_unidad": 40, "unidad_consumo": "g"},
    {"producto_final": "Quesabirrias", "insumo_preparado": "Queso manchego", "cantidad_por_unidad": 35, "unidad_consumo": "g"},
    {"producto_final": "Enfrijoladas", "insumo_preparado": "Pollo preparado", "cantidad_por_unidad": 120, "unidad_consumo": "g"},
    {"producto_final": "Enfrijoladas", "insumo_preparado": "Queso manchego", "cantidad_por_unidad": 35, "unidad_consumo": "g"},
]

SABORES_FLAUTA = ["Pollo", "Papa con chorizo", "Tinga", "Cochinita pibil", "Queso"]
SABORES_AGUA = ["Fresa", "Maracuya con mango", "Horchata", "Pepino limon", "Mango", "Jamaica", "Tamarindo"]
REFRESCOS = {
    "Agua Ciel": 15,
    "Naranjada": 20,
    "Sprite": 20,
    "Fanta": 20,
    "Coca Cola": 25,
    "Del Valle mango": 25,
    "Del Valle durazno": 25,
}
SABORES_BOLIS = ["Oreo", "Fresa", "Nutella", "Cafe"]

PRESENTACION = ["Vaso", "Charola"]
QUITAR_OPCIONES = ["Sin lechuga", "Sin queso", "Sin crema", "Sin salsa"]
SALSAS = ["Salsa verde", "Salsa roja"]
BEBIDAS_COMBO = [f"Agua de {x}" for x in SABORES_AGUA] + list(REFRESCOS.keys())

def slug(text):
    return (
        str(text).lower()
        .replace(" ", "_")
        .replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u")
        .replace("ñ", "n")
    )

FLAUTA_COLS = {sabor: f"flauta_{slug(sabor)}" for sabor in SABORES_FLAUTA}
AGUA_COLS = {sabor: f"agua_{slug(sabor)}" for sabor in SABORES_AGUA}
REFRESCO_COLS = {sabor: f"refresco_{slug(sabor)}" for sabor in REFRESCOS.keys()}
BOLI_COLS = {sabor: f"boli_{slug(sabor)}" for sabor in SABORES_BOLIS}

NUMERIC_ANALYTICS_COLS = (
    ["no_combos", "no_tortas", "no_chilaquiles", "no_cafes"]
    + list(FLAUTA_COLS.values())
    + list(AGUA_COLS.values())
    + list(REFRESCO_COLS.values())
    + list(BOLI_COLS.values())
)

DEFAULT_PRODUCTOS = [
    {"producto_id": "agua", "nombre": "Agua", "categoria": "BEBIDAS", "precio": 25, "tipo": "agua", "icono": "🥤", "requiere_modificador": True, "precio_variable": False, "image_url": "", "activo": True},
    {"producto_id": "flauta", "nombre": "Flauta", "categoria": "FLAUTAS", "precio": 30, "tipo": "flauta_individual", "icono": "🌮", "requiere_modificador": True, "precio_variable": False, "image_url": "", "activo": True},
    {"producto_id": "pedido_flautas", "nombre": "Pedido de flautas", "categoria": "FLAUTAS", "precio": 30, "tipo": "pedido_flautas", "icono": "🌮🌮", "requiere_modificador": True, "precio_variable": True, "image_url": "", "activo": True},
    {"producto_id": "combo", "nombre": "Combo", "categoria": "COMBOS", "precio": 70, "tipo": "combo", "icono": "🥤🌮", "requiere_modificador": True, "precio_variable": False, "image_url": "", "activo": True},
    {"producto_id": "chilaquiles_suizos", "nombre": "Chilaquiles suizos", "categoria": "COMIDA", "precio": 70, "tipo": "simple", "icono": "🍲", "requiere_modificador": False, "precio_variable": False, "image_url": "", "activo": True},
    {"producto_id": "torta_chilaquiles", "nombre": "Torta de chilaquiles", "categoria": "COMIDA", "precio": 65, "tipo": "simple", "icono": "🥖", "requiere_modificador": False, "precio_variable": False, "image_url": "", "activo": True},
    {"producto_id": "refresco", "nombre": "Refresco", "categoria": "BEBIDAS", "precio": 20, "tipo": "refresco", "icono": "🥫", "requiere_modificador": True, "precio_variable": True, "image_url": "", "activo": True},
    {"producto_id": "bolis", "nombre": "Bolis", "categoria": "POSTRES", "precio": 18, "tipo": "bolis", "icono": "🍧", "requiere_modificador": True, "precio_variable": False, "image_url": "", "activo": True},
    {"producto_id": "cafe", "nombre": "Cafe", "categoria": "BEBIDAS", "precio": 20, "tipo": "simple", "icono": "☕", "requiere_modificador": False, "precio_variable": False, "image_url": "", "activo": True},
    {"producto_id": "galletas", "nombre": "Galletas", "categoria": "POSTRES", "precio": 12, "tipo": "simple", "icono": "🍪", "requiere_modificador": False, "precio_variable": False, "image_url": "", "activo": True},
    {"producto_id": "paletas_arroz", "nombre": "Paletas de arroz", "categoria": "POSTRES", "precio": 14, "tipo": "simple", "icono": "🍚", "requiere_modificador": False, "precio_variable": False, "image_url": "", "activo": True},
]



DEFAULT_VARIANTS = [
    {"product_id": "agua", "group_name": "Sabor", "group_type": "single", "required": True, "options": "Fresa, Maracuya con mango, Horchata, Pepino limon, Mango, Jamaica, Tamarindo"},
    {"product_id": "bolis", "group_name": "Sabor", "group_type": "single", "required": True, "options": "Oreo, Fresa, Nutella, Cafe"},
    {"product_id": "refresco", "group_name": "Sabor", "group_type": "single", "required": True, "options": "Agua Ciel, Naranjada, Sprite, Fanta, Coca Cola, Del Valle mango, Del Valle durazno"},
    {"product_id": "flauta", "group_name": "Sabor", "group_type": "single", "required": True, "options": "Pollo, Papa con chorizo, Tinga, Cochinita pibil, Queso"},
    {"product_id": "flauta", "group_name": "Presentacion", "group_type": "single", "required": True, "options": "Vaso, Charola"},
    {"product_id": "flauta", "group_name": "Quitar", "group_type": "multi", "required": False, "options": "Sin lechuga, Sin queso, Sin crema, Sin salsa"},
    {"product_id": "flauta", "group_name": "Salsa", "group_type": "single", "required": False, "options": "Salsa verde, Salsa roja"},
    {"product_id": "pedido_flautas", "group_name": "Rellenos", "group_type": "multi", "required": True, "options": "Pollo, Papa con chorizo, Tinga, Cochinita pibil, Queso"},
    {"product_id": "pedido_flautas", "group_name": "Presentacion", "group_type": "single", "required": True, "options": "Vaso, Charola"},
    {"product_id": "pedido_flautas", "group_name": "Quitar", "group_type": "multi", "required": False, "options": "Sin lechuga, Sin queso, Sin crema, Sin salsa"},
    {"product_id": "pedido_flautas", "group_name": "Salsa", "group_type": "single", "required": False, "options": "Salsa verde, Salsa roja"},
    {"product_id": "combo", "group_name": "Sabor 1", "group_type": "single", "required": True, "options": "Pollo, Papa con chorizo, Tinga, Cochinita pibil, Queso"},
    {"product_id": "combo", "group_name": "Sabor 2", "group_type": "single", "required": True, "options": "Pollo, Papa con chorizo, Tinga, Cochinita pibil, Queso"},
    {"product_id": "combo", "group_name": "Bebida", "group_type": "single", "required": True, "options": "Agua de Fresa, Agua de Maracuya con mango, Agua de Horchata, Agua de Pepino limon, Agua de Mango, Agua de Jamaica, Agua de Tamarindo, Agua Ciel, Naranjada, Sprite, Fanta, Coca Cola, Del Valle mango, Del Valle durazno"},
    {"product_id": "combo", "group_name": "Presentacion", "group_type": "single", "required": True, "options": "Vaso, Charola"},
    {"product_id": "combo", "group_name": "Quitar", "group_type": "multi", "required": False, "options": "Sin lechuga, Sin queso, Sin crema, Sin salsa"},
    {"product_id": "combo", "group_name": "Salsa", "group_type": "single", "required": False, "options": "Salsa verde, Salsa roja"},
]

DEFAULT_CATEGORIAS = ["ALL", "FLAUTAS", "COMBOS", "BEBIDAS", "COMIDA", "POSTRES"]
ESTADOS_PEDIDO = ["Pendiente", "En preparacion", "Listo", "Entregado", "Cancelado"]

# =========================
# ESTADO
# =========================

if "cart" not in st.session_state:
    st.session_state.cart = []

if "selected_category" not in st.session_state:
    st.session_state.selected_category = "ALL"

if "last_ticket_cliente" not in st.session_state:
    st.session_state.last_ticket_cliente = None

if "last_ticket_cocina" not in st.session_state:
    st.session_state.last_ticket_cocina = None

if "order_counter" not in st.session_state:
    if ORDERS_FILE.exists():
        try:
            existing = pd.read_csv(ORDERS_FILE)
            st.session_state.order_counter = int(pd.to_numeric(existing["pedido_id"], errors="coerce").max()) + 1 if len(existing) else 1
        except Exception:
            st.session_state.order_counter = 1
    else:
        st.session_state.order_counter = 1

if "config_selected_product_id" not in st.session_state:
    st.session_state.config_selected_product_id = None

# =========================
# ESTILOS
# =========================

st.markdown("""
<style>
    :root {
        --flaut-yellow: #FFC400;
        --flaut-orange: #FF8A00;
        --flaut-dark: #1F2937;
        --flaut-gray: #4B5563;
        --flaut-bg: #FFF7E6;
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #FFC400 0%, #FFE082 100%);
    }

    section[data-testid="stSidebar"] * {
        color: #111827;
    }

    div.stButton > button[kind="primary"] {
        background-color: #FF8A00;
        border-color: #FF8A00;
        color: white;
        font-weight: 800;
    }

    div.stButton > button:hover {
        border-color: #FF8A00;
        color: #111827;
    }

    .block-container {padding-top: 1rem; padding-left: 1rem; padding-right: 1rem; max-width: 1500px;}
    .topbar {display:flex; align-items:center; gap:14px; margin-bottom:8px;}
    .menu-icon {font-size:2rem; color:#374151;}
    .checkout-title {font-size:2rem; font-weight:900; color:#374151;}
    .product-card {height:170px; border-radius:10px; overflow:hidden; background:#1F2937; border:1px solid #e5e7eb; box-shadow:0 1px 4px rgba(0,0,0,0.15); margin-bottom:6px;}
    .product-image {height:92px; background:#f8fafc; display:flex; align-items:center; justify-content:center; font-size:3.1rem;}
    .product-footer {background:#1F2937; color:white; padding:8px; height:78px;}
    .product-name {font-size:1.05rem; font-weight:900; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
    .product-price {font-size:1rem; font-weight:800; margin-top:2px;}
    .cart-box {border:1px solid #e5e7eb; border-radius:12px; padding:12px; background:#ffffff;}
    .cart-title {font-size:1.5rem; font-weight:900; color:#374151; margin-bottom:10px;}
    .cart-item {border-bottom:1px solid #e5e7eb; padding:9px 0;}
    .cart-item-title {font-weight:900; color:#111827;}
    .cart-item-detail {font-size:0.86rem; color:#4b5563; line-height:1.25rem;}
    .cart-total {font-size:2rem; font-weight:900; text-align:center; color:#111827; margin-top:16px; padding:14px; border:2px solid #30d4b0; border-radius:12px;}
    .ticket-box {border:2px dashed #555; padding:16px; border-radius:10px; background:#fff; font-family:monospace; white-space:pre-wrap; color:#111;}
    .modal-title {font-size:1.6rem; font-weight:900; color:#111827; margin-bottom:0.2rem;}
    .modal-price {font-size:1.1rem; font-weight:800; color:#30b99c; margin-bottom:0.8rem;}
    .section-title {font-size:1.7rem; font-weight:900; color:#111827; margin-top:0.5rem; margin-bottom:0.4rem;}
    .admin-product-row {padding:10px 12px; border:1px solid #e5e7eb; border-radius:10px; margin-bottom:8px; background:#fff;}
    .muted {color:#6b7280; font-size:0.9rem;}
</style>
""", unsafe_allow_html=True)


# =========================
# CONFIGURACION EDITABLE
# =========================

def normalize_bool(value):
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ["true", "1", "si", "sí", "yes", "activo"]

def load_team_members():
    if not TEAM_CONFIG_FILE.exists():
        pd.DataFrame({"empleado": DEFAULT_EMPLEADOS, "activo": [True] * len(DEFAULT_EMPLEADOS)}).to_csv(TEAM_CONFIG_FILE, index=False, encoding="utf-8-sig")

    df = pd.read_csv(TEAM_CONFIG_FILE)
    if "empleado" not in df.columns:
        df["empleado"] = DEFAULT_EMPLEADOS
    if "activo" not in df.columns:
        df["activo"] = True

    df["empleado"] = df["empleado"].astype(str).str.strip()
    df = df[df["empleado"] != ""].copy()
    df["activo"] = df["activo"].apply(normalize_bool)

    current_members = df["empleado"].tolist()
    if (
        len(current_members) == len(LEGACY_DEFAULT_EMPLEADOS)
        and set(current_members) == set(LEGACY_DEFAULT_EMPLEADOS)
        and df["activo"].all()
    ):
        df = pd.DataFrame({"empleado": DEFAULT_EMPLEADOS, "activo": [True] * len(DEFAULT_EMPLEADOS)})
        df.to_csv(TEAM_CONFIG_FILE, index=False, encoding="utf-8-sig")

    activos = df[df["activo"]]["empleado"].tolist()
    return activos

def load_products(include_inactive=False):
    if not PRODUCTS_CONFIG_FILE.exists():
        pd.DataFrame(DEFAULT_PRODUCTOS).to_csv(PRODUCTS_CONFIG_FILE, index=False, encoding="utf-8-sig")

    df = pd.read_csv(PRODUCTS_CONFIG_FILE)

    required = {
        "producto_id": "",
        "nombre": "",
        "categoria": "GENERAL",
        "precio": 0,
        "costo_produccion": None,
        "tipo": "simple",
        "icono": "🍽️",
        "image_url": "",
        "requiere_modificador": False,
        "precio_variable": False,
        "activo": True,
    }

    for col, default in required.items():
        if col not in df.columns:
            df[col] = default

    df["producto_id"] = df["producto_id"].astype(str).str.strip()
    df["nombre"] = df["nombre"].astype(str).str.strip()
    df["categoria"] = df["categoria"].astype(str).str.strip().str.upper()
    df["tipo"] = df["tipo"].astype(str).str.strip()
    df["icono"] = df["icono"].astype(str)
    if "image_url" not in df.columns:
        df["image_url"] = ""
    df["image_url"] = df["image_url"].fillna("").astype(str)
    df["precio"] = pd.to_numeric(df["precio"], errors="coerce").fillna(0)
    if "costo_produccion" not in df.columns:
        df["costo_produccion"] = df["precio"] * 0.5
    else:
        df["costo_produccion"] = pd.to_numeric(
            df["costo_produccion"],
            errors="coerce",
        ).fillna(df["precio"] * 0.5)
    df["requiere_modificador"] = df["requiere_modificador"].apply(normalize_bool)
    df["precio_variable"] = df["precio_variable"].apply(normalize_bool)
    df["activo"] = df["activo"].apply(normalize_bool)

    df = df[(df["producto_id"] != "") & (df["nombre"] != "")].copy()

    if not include_inactive:
        df = df[df["activo"]].copy()

    return df.to_dict("records")

def save_products_config(df):
    df = df.copy()
    if "producto_id" not in df.columns:
        df["producto_id"] = df["nombre"].apply(slug)
    df["producto_id"] = df["producto_id"].astype(str).str.strip()
    df["nombre"] = df["nombre"].astype(str).str.strip()
    df["categoria"] = df["categoria"].astype(str).str.strip().str.upper()
    df["precio"] = pd.to_numeric(df["precio"], errors="coerce").fillna(0)
    if "costo_produccion" not in df.columns:
        df["costo_produccion"] = df["precio"] * 0.5
    else:
        df["costo_produccion"] = pd.to_numeric(
            df["costo_produccion"],
            errors="coerce",
        ).fillna(df["precio"] * 0.5)
    if "image_url" not in df.columns:
        df["image_url"] = ""
    df["image_url"] = df["image_url"].fillna("").astype(str)
    df["activo"] = df["activo"].apply(normalize_bool)
    df["requiere_modificador"] = df["requiere_modificador"].apply(normalize_bool)
    df["precio_variable"] = df["precio_variable"].apply(normalize_bool)

    df.loc[df["producto_id"] == "", "producto_id"] = df.loc[df["producto_id"] == "", "nombre"].apply(slug)
    df = df.drop_duplicates(subset=["producto_id"], keep="first")
    df.to_csv(PRODUCTS_CONFIG_FILE, index=False, encoding="utf-8-sig")

def save_team_config(df):
    df = df.copy()
    if "empleado" not in df.columns:
        df["empleado"] = ""
    if "activo" not in df.columns:
        df["activo"] = True
    df["empleado"] = df["empleado"].astype(str).str.strip()
    df = df[df["empleado"] != ""].copy()
    df["activo"] = df["activo"].apply(normalize_bool)
    if not (df["empleado"] == "Admin").any():
        df = pd.concat([pd.DataFrame([{"empleado": "Admin", "activo": True}]), df], ignore_index=True)
    df = df.drop_duplicates(subset=["empleado"], keep="first")
    df.to_csv(TEAM_CONFIG_FILE, index=False, encoding="utf-8-sig")

def get_categories():
    products = load_products(include_inactive=False)
    cats = sorted({p["categoria"] for p in products if p.get("categoria")})
    preferred = [c for c in ["FLAUTAS", "COMBOS", "BEBIDAS", "COMIDA", "POSTRES"] if c in cats]
    others = [c for c in cats if c not in preferred]
    return ["ALL"] + preferred + others


def create_default_variant_rows(product_id, product_type):
    template_map = {
        "agua": "agua",
        "bolis": "bolis",
        "refresco": "refresco",
        "combo": "combo",
        "flauta_individual": "flauta",
        "pedido_flautas": "pedido_flautas",
    }
    template_id = template_map.get(str(product_type), str(product_id))
    defaults = [r.copy() for r in DEFAULT_VARIANTS if r["product_id"] == template_id]
    for r in defaults:
        r["product_id"] = product_id
    return defaults

def ensure_variants_file():
    if not PRODUCT_VARIANTS_FILE.exists():
        pd.DataFrame(DEFAULT_VARIANTS).to_csv(PRODUCT_VARIANTS_FILE, index=False, encoding="utf-8-sig")

def load_product_variants(product_id=None):
    ensure_variants_file()
    df = pd.read_csv(PRODUCT_VARIANTS_FILE)
    required_cols = {"product_id": "", "group_name": "", "group_type": "single", "required": False, "options": ""}
    for col, default in required_cols.items():
        if col not in df.columns:
            df[col] = default
    df["required"] = df["required"].apply(normalize_bool)
    df["group_type"] = df["group_type"].astype(str).fillna("single")
    if product_id is not None:
        return df[df["product_id"].astype(str) == str(product_id)].copy()
    return df

def save_product_variants(product_id, variant_df):
    ensure_variants_file()
    all_df = load_product_variants()
    all_df = all_df[all_df["product_id"].astype(str) != str(product_id)].copy()
    if variant_df is None or len(variant_df) == 0:
        all_df.to_csv(PRODUCT_VARIANTS_FILE, index=False, encoding="utf-8-sig")
        return
    df = variant_df.copy()
    if "product_id" not in df.columns:
        df["product_id"] = product_id
    df["product_id"] = str(product_id)
    df["group_name"] = df["group_name"].fillna("").astype(str).str.strip()
    df["group_type"] = df["group_type"].fillna("single").astype(str).str.strip()
    df["required"] = df["required"].apply(normalize_bool)
    df["options"] = df["options"].fillna("").astype(str)
    df = df[df["group_name"] != ""].copy()
    all_df = pd.concat([all_df, df], ignore_index=True)
    all_df.to_csv(PRODUCT_VARIANTS_FILE, index=False, encoding="utf-8-sig")

def get_variant_options(product_id, group_name, fallback=None):
    df = load_product_variants(product_id)
    row = df[df["group_name"].astype(str) == str(group_name)]
    if row.empty:
        return list(fallback) if fallback is not None else []
    options_raw = str(row.iloc[0]["options"]).strip()
    if not options_raw:
        return list(fallback) if fallback is not None else []
    return [x.strip() for x in options_raw.split(",") if str(x).strip()]

def get_variant_count(product_id):
    return len(load_product_variants(product_id))

def upsert_product(product_data):
    products = pd.DataFrame(load_products(include_inactive=True))
    if products.empty:
        products = pd.DataFrame(columns=["producto_id", "nombre", "categoria", "precio", "tipo", "icono", "image_url", "requiere_modificador", "precio_variable", "activo"])
    pid = product_data["producto_id"]
    if (products["producto_id"] == pid).any():
        for k, v in product_data.items():
            products.loc[products["producto_id"] == pid, k] = v
    else:
        products = pd.concat([products, pd.DataFrame([product_data])], ignore_index=True)
    save_products_config(products)

def delete_product(product_id):
    products = pd.DataFrame(load_products(include_inactive=True))
    products = products[products["producto_id"] != product_id].copy()
    save_products_config(products)
    save_product_variants(product_id, pd.DataFrame(columns=["product_id", "group_name", "group_type", "required", "options"]))


# =========================
# FUNCIONES
# =========================

def money(x):
    return f"${float(x):,.2f}"

def money_integer(x):
    return f"${int(round(float(x))):,}"

def get_cart_total():
    return sum(float(item["total"]) for item in st.session_state.cart)

def get_product(product_name):
    products = load_products(include_inactive=False)
    return next(p for p in products if p["nombre"] == product_name)

def summarize_modifiers(modifiers):
    if not modifiers:
        return ""
    parts = []
    for key, value in modifiers.items():
        if key == "Flautas Cantidades":
            continue
        if value is None or value == "" or value == [] or value == {}:
            continue
        if isinstance(value, list):
            parts.append(f"{key}: {', '.join(value)}")
        elif isinstance(value, dict):
            dict_text = ", ".join([f"{k}: {v}" for k, v in value.items() if v])
            if dict_text:
                parts.append(f"{key}: {dict_text}")
        else:
            parts.append(f"{key}: {value}")
    return " | ".join(parts)

def add_to_cart(product, modifiers=None, quantity=1, notes="", unit_price=None, total_override=None):
    modifiers = modifiers or {}
    price = unit_price if unit_price is not None else product["precio"]
    total = total_override if total_override is not None else price * quantity
    st.session_state.cart.append({
        "id": str(uuid.uuid4()),
        "producto_id": product.get("producto_id", slug(product["nombre"])),
        "producto": product["nombre"],
        "categoria": product["categoria"],
        "tipo": product["tipo"],
        "precio_unitario": price,
        "cantidad": int(quantity),
        "total": total,
        "modificadores": modifiers,
        "notas": notes
    })

def init_analytics_counts():
    return {col: 0 for col in NUMERIC_ANALYTICS_COLS}

def get_item_analytics_counts(item):
    counts = init_analytics_counts()
    product = item.get("producto", "")
    product_id = item.get("producto_id", "")
    tipo = item.get("tipo", "")
    qty = int(item["cantidad"])
    mods = item.get("modificadores", {}) or {}

    if product_id == "combo" or tipo == "combo" or product == "Combo":
        counts["no_combos"] += qty
        for field in ["Sabor 1", "Sabor 2"]:
            sabor = mods.get(field, "")
            if sabor in FLAUTA_COLS:
                counts[FLAUTA_COLS[sabor]] += qty
        bebida = mods.get("Bebida", "")
        if str(bebida).startswith("Agua de "):
            sabor_agua = bebida.replace("Agua de ", "")
            if sabor_agua in AGUA_COLS:
                counts[AGUA_COLS[sabor_agua]] += qty
        elif bebida in REFRESCO_COLS:
            counts[REFRESCO_COLS[bebida]] += qty

    elif product_id == "flauta" or tipo == "flauta_individual" or product == "Flauta":
        sabor = mods.get("Sabor", "")
        if sabor in FLAUTA_COLS:
            counts[FLAUTA_COLS[sabor]] += qty

    elif product_id == "pedido_flautas" or tipo == "pedido_flautas" or product == "Pedido de flautas":
        flauta_counts = mods.get("Flautas Cantidades", {}) or {}
        for sabor, cantidad in flauta_counts.items():
            if sabor in FLAUTA_COLS:
                counts[FLAUTA_COLS[sabor]] += int(cantidad)

    elif product_id == "torta_chilaquiles" or product == "Torta de chilaquiles":
        counts["no_tortas"] += qty

    elif product_id == "chilaquiles_suizos" or product == "Chilaquiles suizos":
        counts["no_chilaquiles"] += qty

    elif product_id == "agua" or tipo == "agua" or product == "Agua":
        sabor = mods.get("Sabor", "")
        if sabor in AGUA_COLS:
            counts[AGUA_COLS[sabor]] += qty

    elif product_id == "refresco" or tipo == "refresco" or product == "Refresco":
        sabor = mods.get("Sabor", "")
        if sabor in REFRESCO_COLS:
            counts[REFRESCO_COLS[sabor]] += qty

    elif product_id == "bolis" or tipo == "bolis" or product == "Bolis":
        sabor = mods.get("Sabor", "")
        if sabor in BOLI_COLS:
            counts[BOLI_COLS[sabor]] += qty

    elif product_id == "cafe" or product == "Cafe":
        counts["no_cafes"] += qty

    return counts

def normalize_kyte_text(value):
    normalized = unicodedata.normalize("NFKD", str(value or ""))
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", normalized).strip().lower()

def identify_kyte_column(columns, candidates):
    normalized = {
        normalize_kyte_text(column).replace("_", " ").replace("/", " "): column
        for column in columns
    }
    for candidate in candidates:
        if candidate in normalized:
            return normalized[candidate]
    return None

def classify_kyte_item(item_description):
    normalized = normalize_kyte_text(item_description)
    if "combo" in normalized:
        return "Combos", "Combo", ""
    if "quesabirria" in normalized:
        return "Quesabirrias", "Quesabirrias", ""
    if "guajolota" in normalized:
        return "Guajolotas", "Guajolotas", ""
    if "enfrijolada" in normalized:
        return "Enfrijoladas", "Enfrijoladas", ""
    if "enchilada" in normalized and "suiza" in normalized:
        return "Enchiladas suizas", "Enchiladas suizas", ""
    if "enchilada" in normalized:
        return "Enchiladas", "Enchiladas", ""
    if "torta" in normalized and "chilaquil" in normalized:
        return "Tortas de chilaquiles", "Torta de chilaquiles", ""
    if "chilaquil" in normalized:
        product = "Chilaquiles suizos" if "suizo" in normalized else str(item_description).strip()
        return "Chilaquiles", product, ""
    if "sope" in normalized:
        return "Sopes", "Sopes", ""
    if "torta" in normalized:
        return "Tortas", "Tortas", ""
    if "flauta" in normalized:
        flavor = ""
        if "cochinita" in normalized:
            flavor = "cochinita"
        elif "tinga" in normalized:
            flavor = "tinga"
        elif "queso" in normalized:
            flavor = "queso"
        elif "papa" in normalized:
            flavor = "papa"
        elif "pollo" in normalized:
            flavor = "pollo"
        elif "birria" in normalized:
            flavor = "birria"
        product = f"Flauta de {flavor}" if flavor else "Flauta sin clasificar"
        return "Flautas individuales", product, flavor
    if "agua" in normalized:
        return "Aguas", "Agua", ""
    if "boli" in normalized:
        return "Bolis", "Bolis", ""
    if "refresco" in normalized:
        return "Refrescos", "Refrescos", ""
    if "cafe" in normalized:
        return "Cafés", "Cafés", ""
    if "birria" in normalized:
        return "Birria", "Birria", ""
    return "Otros", str(item_description).strip(), ""

def get_combo_flute_products(item_description, quantity):
    normalized = normalize_kyte_text(item_description)
    flavors = []
    for token, product in [
        ("cochinita", "Flauta de cochinita"),
        ("tinga", "Flauta de tinga"),
        ("queso", "Flauta de queso"),
        ("papa", "Flauta de papa"),
        ("pollo", "Flauta de pollo"),
        ("birria", "Flauta de birria"),
    ]:
        if token in normalized:
            flavors.append(product)
    if len(flavors) == 1:
        flavors.append(flavors[0])
    if len(flavors) >= 2:
        return [(product, int(quantity)) for product in flavors[:2]]
    return [("Flauta sin clasificar", int(quantity) * 2)]

def parse_kyte_csv_bytes(csv_bytes):
    dataframe = None
    for encoding in ("utf-8-sig", "cp1252", "utf-16"):
        try:
            dataframe = pd.read_csv(
                BytesIO(csv_bytes),
                encoding=encoding,
                sep=None,
                engine="python",
            )
            break
        except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError):
            continue
    if dataframe is None or dataframe.empty:
        raise ValueError("El CSV de Kyte está vacío o no se pudo leer.")

    items_column = identify_kyte_column(
        dataframe.columns,
        ["items description", "item description", "items", "description"],
    )
    date_column = identify_kyte_column(
        dataframe.columns,
        [
            "date", "datetime", "date time", "created at", "created date",
            "date created", "transaction date", "sale date", "order date",
            "closing date", "created", "fecha", "fecha hora", "fecha/hora",
            "fecha de venta", "fecha de creacion", "fecha de cierre",
        ],
    )
    if not items_column:
        raise ValueError(
            "No encontré la columna Items Description. Columnas del CSV: "
            + ", ".join(str(column) for column in dataframe.columns)
        )
    if not date_column:
        raise ValueError(
            "No encontré la columna de fecha de venta. Columnas del CSV: "
            + ", ".join(str(column) for column in dataframe.columns)
        )

    ticket_column = identify_kyte_column(
        dataframe.columns,
        ["ticket id", "ticket number", "order id", "order number", "receipt", "folio", "number", "id"],
    )
    total_column = identify_kyte_column(
        dataframe.columns,
        ["total", "total amount", "grand total", "sale total", "importe total"],
    )
    payment_column = identify_kyte_column(
        dataframe.columns,
        ["payment method", "payment", "forma de pago", "metodo de pago"],
    )
    status_column = identify_kyte_column(dataframe.columns, ["status", "estado"])
    parsed_dates = pd.to_datetime(
        dataframe[date_column],
        format="%m/%d/%Y %I:%M %p",
        errors="coerce",
    )
    missing_dates = parsed_dates.isna()
    if missing_dates.any():
        fallback_dates = pd.to_datetime(
            dataframe.loc[missing_dates, date_column],
            errors="coerce",
            dayfirst=False,
        )
        parsed_dates.loc[missing_dates] = fallback_dates
    item_pattern = re.compile(
        r"(?:^|,\s*)(\d+)\s*[x×]\s*(.*?)(?=,\s*\d+\s*[x×]\s*|$)",
        flags=re.IGNORECASE | re.DOTALL,
    )
    sales_rows = []
    component_rows = []
    parse_errors = []

    for row_index, row in dataframe.iterrows():
        sale_date = parsed_dates.iloc[row_index]
        if pd.isna(sale_date):
            parse_errors.append(f"Fila {row_index + 2}: no se reconoció la fecha.")
            continue
        status = (
            str(row[status_column]).strip()
            if status_column and pd.notna(row[status_column])
            else ""
        )
        if any(term in normalize_kyte_text(status) for term in ("cancel", "refund", "void", "anulad")):
            continue
        ticket_id = (
            str(row[ticket_column]).strip()
            if ticket_column and pd.notna(row[ticket_column])
            else f"Fila {row_index + 2}"
        )
        raw_total = row[total_column] if total_column else None
        try:
            ticket_total = float(str(raw_total).replace("$", "").replace(",", "")) if pd.notna(raw_total) else float("nan")
        except (TypeError, ValueError):
            ticket_total = float("nan")
        payment_method = (
            str(row[payment_column]).strip()
            if payment_column and pd.notna(row[payment_column])
            else "Sin clasificar"
        )
        raw_description = row[items_column]
        description = "" if pd.isna(raw_description) else str(raw_description).strip()
        matches = list(item_pattern.finditer(description))
        if not matches and description:
            parse_errors.append(f"Ticket {ticket_id}: no se pudo interpretar “{description}”.")
            continue

        for match in matches:
            quantity = int(match.group(1))
            item_description = match.group(2).strip()
            category, product, flavor = classify_kyte_item(item_description)
            sales_rows.append({
                "fecha": sale_date.date(),
                "ticket_id": ticket_id,
                "producto_final": product,
                "categoria": category,
                "sabor": flavor,
                "cantidad": quantity,
                "descripcion_original": item_description,
                "venta_total": ticket_total,
                "metodo_pago": payment_method,
                "estado": status,
            })

            if pd.notna(ticket_total) and ticket_total <= 0:
                continue

            if category == "Combos":
                for component_product, component_quantity in get_combo_flute_products(
                    item_description,
                    quantity,
                ):
                    component_rows.append({
                        "fecha": sale_date.date(),
                        "ticket_id": ticket_id,
                        "producto_final": component_product,
                        "cantidad": component_quantity,
                    })
                component_rows.append({
                    "fecha": sale_date.date(),
                    "ticket_id": ticket_id,
                    "producto_final": "Agua",
                    "cantidad": quantity,
                })
            elif category == "Flautas individuales" and product == "Flauta sin clasificar":
                component_rows.append({
                    "fecha": sale_date.date(),
                    "ticket_id": ticket_id,
                    "producto_final": product,
                    "cantidad": quantity,
                })
            else:
                component_rows.append({
                    "fecha": sale_date.date(),
                    "ticket_id": ticket_id,
                    "producto_final": product,
                    "cantidad": quantity,
                })

    return pd.DataFrame(sales_rows), pd.DataFrame(component_rows), parse_errors

def kyte_sales_file_recency_key(file_metadata):
    filename = str(file_metadata.get("name", ""))
    period = re.search(r"(\d{8})_(\d{8})(?:\.csv)?$", filename, flags=re.IGNORECASE)
    period_end = date.min
    if period:
        try:
            period_end = datetime.strptime(period.group(2), "%Y%m%d").date()
        except ValueError:
            pass
    return (
        period_end,
        str(file_metadata.get("modifiedTime", "")),
        filename.casefold(),
    )

@st.cache_data(ttl=300, show_spinner=False)
def load_kyte_csv_from_drive():
    try:
        from google.auth.transport.requests import AuthorizedSession
        from google.auth.exceptions import GoogleAuthError
        from google.oauth2.service_account import Credentials
        from requests.exceptions import RequestException
    except ImportError as error:
        raise RuntimeError("Faltan librerías para leer Google Drive.") from error

    credentials = load_gsheets_credentials(
        Credentials,
        ["https://www.googleapis.com/auth/drive.readonly"],
    )
    if credentials is None:
        raise RuntimeError(
            "Configura la cuenta de servicio de Google en Streamlit secrets para leer el CSV."
        )
    session = AuthorizedSession(credentials)
    api_url = "https://www.googleapis.com/drive/v3/files"
    files = []
    page_token = None
    try:
        while True:
            params = {
                "q": f"'{KYTE_SALES_FOLDER_ID}' in parents and trashed = false",
                "fields": "nextPageToken,files(id,name,mimeType,modifiedTime)",
                "pageSize": 1000,
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            }
            if page_token:
                params["pageToken"] = page_token
            response = session.get(api_url, params=params, timeout=30)
            response.raise_for_status()
            listing = response.json()
            files.extend(listing.get("files", []))
            page_token = listing.get("nextPageToken")
            if not page_token:
                break

        csv_files = [item for item in files if str(item.get("name", "")).lower().endswith(".csv")]
        if not csv_files:
            raise RuntimeError("No se encontraron archivos CSV en la carpeta de Kyte.")
        source_file = max(csv_files, key=kyte_sales_file_recency_key)
        download = session.get(
            f"{api_url}/{source_file['id']}",
            params={"alt": "media"},
            timeout=60,
        )
        download.raise_for_status()
        return download.content, source_file["name"], source_file.get("modifiedTime", "")
    except (RequestException, GoogleAuthError) as error:
        raise RuntimeError(
            "No se pudo acceder a la carpeta o descargar el CSV. Comparte la carpeta de Drive "
            "con la cuenta de servicio de la app como Lector."
        ) from error
    except ValueError as error:
        raise RuntimeError(f"Drive devolvió una respuesta inválida: {error}") from error

def next_purchase_evidence_number(existing_file_names, purchase_date, turno=FIRST_SHIFT):
    date_prefix = purchase_date.strftime("%Y%m%d")
    slug = shift_evidence_slug(turno)
    pattern = re.compile(
        rf"^{re.escape(date_prefix)}_{slug}_imagen(\d+)\.(?:jpg|jpeg|png|webp)$",
        flags=re.IGNORECASE,
    )
    legacy_pattern = re.compile(
        rf"^{re.escape(date_prefix)}_imagen(\d+)\.(?:jpg|jpeg|png|webp)$",
        flags=re.IGNORECASE,
    )
    existing_numbers = [
        int(match.group(1))
        for file_name in existing_file_names
        if (
            (match := pattern.match(str(file_name)))
            or (
                normalize_shift(turno) == FIRST_SHIFT
                and (match := legacy_pattern.match(str(file_name)))
            )
        )
    ]
    return max(existing_numbers, default=0) + 1

def google_drive_error_detail(error):
    response = getattr(error, "response", None)
    if response is None:
        return str(error)
    try:
        payload = response.json()
    except (ValueError, AttributeError):
        return f"HTTP {response.status_code}: {error}"

    api_error = payload.get("error", {}) if isinstance(payload, dict) else {}
    if not isinstance(api_error, dict):
        return f"HTTP {response.status_code}: {error}"
    message = str(api_error.get("message", "")).strip()
    reasons = []
    error_details = []
    for key in ("errors", "details"):
        entries = api_error.get(key, [])
        if isinstance(entries, list):
            error_details.extend(entries)
    for detail in error_details:
        if isinstance(detail, dict):
            reason = detail.get("reason")
            if reason and reason not in reasons:
                reasons.append(str(reason))
    description = message or str(error)
    if reasons:
        description += f" (motivo: {', '.join(reasons)})"
    return f"HTTP {response.status_code}: {description}"

def upload_purchase_evidence(photo, purchase_date, turno=FIRST_SHIFT):
    try:
        import json
        from google.auth.transport.requests import AuthorizedSession
        from google.auth.exceptions import GoogleAuthError
        from google.oauth2.service_account import Credentials
        from requests.exceptions import RequestException
    except ImportError as error:
        return False, f"Faltan librerías para subir imágenes a Google Drive: {error}"

    mime_types = {
        "image/jpeg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
    }
    extension = mime_types.get(photo.type)
    if not extension:
        return False, "La cámara devolvió un formato de imagen no compatible."

    try:
        credentials = load_gsheets_credentials(
            Credentials,
            ["https://www.googleapis.com/auth/drive"],
        )
    except (GoogleAuthError, OSError, ValueError) as error:
        return False, f"No se pudieron cargar las credenciales de Google: {error}"
    if credentials is None:
        return False, "Configura las credenciales de Google de la aplicación para subir evidencias."

    api_url = "https://www.googleapis.com/drive/v3/files"
    date_prefix = purchase_date.strftime("%Y%m%d")
    slug = shift_evidence_slug(turno)
    drive_operation = "consultar la carpeta"
    try:
        session = AuthorizedSession(credentials)
        file_names = []
        page_token = None
        while True:
            params = {
                "q": (
                    f"'{PURCHASE_EVIDENCE_FOLDER_ID}' in parents "
                    f"and name contains '{date_prefix}' and trashed = false"
                ),
                "fields": "nextPageToken,files(id,name)",
                "pageSize": 1000,
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            }
            if page_token:
                params["pageToken"] = page_token
            response = session.get(api_url, params=params, timeout=30)
            response.raise_for_status()
            listing = response.json()
            file_names.extend(
                item.get("name", "")
                for item in listing.get("files", [])
            )
            page_token = listing.get("nextPageToken")
            if not page_token:
                break

        image_number = next_purchase_evidence_number(file_names, purchase_date, turno)
        file_name = f"{date_prefix}_{slug}_imagen{image_number}.{extension}"
        metadata = {
            "name": file_name,
            "parents": [PURCHASE_EVIDENCE_FOLDER_ID],
        }
        drive_operation = "subir el archivo"
        upload_response = session.post(
            "https://www.googleapis.com/upload/drive/v3/files",
            params={
                "uploadType": "multipart",
                "fields": "id,name",
                "supportsAllDrives": "true",
            },
            files={
                "metadata": ("metadata", json.dumps(metadata), "application/json"),
                "file": (file_name, photo.getvalue(), photo.type),
            },
            timeout=60,
        )
        upload_response.raise_for_status()
        uploaded_file = upload_response.json()
        if not uploaded_file.get("id"):
            return False, "Google Drive no confirmó el archivo subido."
        return True, f"Imagen guardada en Drive como {file_name}."
    except (RequestException, GoogleAuthError) as error:
        response = getattr(error, "response", None)
        detail = google_drive_error_detail(error)
        if response is not None and response.status_code == 403:
            if drive_operation == "subir el archivo":
                return False, (
                    "Google rechazó la subida. Confirma que la carpeta esté dentro de "
                    "una Unidad compartida real y que la cuenta de servicio sea miembro "
                    "de esa unidad con rol Colaborador/Contributor. También verifica que "
                    "Google Drive API esté habilitada en el proyecto de Google Cloud de "
                    f"la cuenta de servicio. Detalle de Google: {detail}"
                )
            return False, (
                "Google rechazó la consulta de archivos. Confirma que el ID sea el de "
                "una carpeta dentro de la Unidad compartida, que la cuenta de servicio "
                "sea miembro con rol Colaborador/Contributor y que Google Drive API esté "
                f"habilitada en su proyecto. Detalle de Google: {detail}"
            )
        return False, (
            f"No se pudo {drive_operation}. "
            f"Detalle: {detail}"
        )
    except ValueError as error:
        return False, f"Google Drive devolvió una respuesta inválida: {error}"

def load_purchase_evidence_for_telegram(purchase_date, turno=FIRST_SHIFT):
    try:
        from google.auth.transport.requests import AuthorizedSession
        from google.auth.exceptions import GoogleAuthError
        from google.oauth2.service_account import Credentials
        from requests.exceptions import RequestException
    except ImportError as error:
        return [], f"Faltan librerías para leer las evidencias de Drive: {error}"

    try:
        credentials = load_gsheets_credentials(
            Credentials,
            ["https://www.googleapis.com/auth/drive"],
        )
    except (GoogleAuthError, OSError, ValueError) as error:
        return [], f"No se pudieron cargar las credenciales de Drive: {error}"
    if credentials is None:
        return [], "No están configuradas las credenciales de Google Drive."

    date_prefix = purchase_date.strftime("%Y%m%d")
    slug = shift_evidence_slug(turno)
    file_pattern = re.compile(
        rf"^{re.escape(date_prefix)}_{slug}_imagen(\d+)\.(jpg|jpeg|png|webp)$",
        flags=re.IGNORECASE,
    )
    legacy_pattern = re.compile(
        rf"^{re.escape(date_prefix)}_imagen(\d+)\.(jpg|jpeg|png|webp)$",
        flags=re.IGNORECASE,
    )

    def evidence_match(file_name):
        match = file_pattern.match(str(file_name))
        if match:
            return match
        if normalize_shift(turno) == FIRST_SHIFT:
            return legacy_pattern.match(str(file_name))
        return None

    api_url = "https://www.googleapis.com/drive/v3/files"
    try:
        session = AuthorizedSession(credentials)
        files = []
        page_token = None
        while True:
            params = {
                "q": (
                    f"'{PURCHASE_EVIDENCE_FOLDER_ID}' in parents "
                    f"and name contains '{date_prefix}' and trashed = false"
                ),
                "fields": "nextPageToken,files(id,name,mimeType)",
                "pageSize": 1000,
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            }
            if page_token:
                params["pageToken"] = page_token
            response = session.get(api_url, params=params, timeout=30)
            response.raise_for_status()
            listing = response.json()
            files.extend(
                item for item in listing.get("files", [])
                if evidence_match(item.get("name", ""))
            )
            page_token = listing.get("nextPageToken")
            if not page_token:
                break

        files.sort(
            key=lambda item: (
                int(evidence_match(item["name"]).group(1)),
                item["name"],
            )
        )
        photos = []
        for item in files:
            response = session.get(
                f"{api_url}/{item['id']}",
                params={"alt": "media", "supportsAllDrives": "true"},
                timeout=60,
            )
            response.raise_for_status()
            photos.append({
                "name": item["name"],
                "mime_type": item.get("mimeType", "image/jpeg"),
                "content": response.content,
            })
        return photos, None
    except (RequestException, GoogleAuthError) as error:
        return [], (
            "No se pudieron recuperar las fotos de Drive. Comprueba que la cuenta de "
            "servicio tenga acceso a la carpeta en la Unidad compartida y que Google "
            f"Drive API esté habilitada. Detalle de Google: {google_drive_error_detail(error)}"
        )
    except ValueError as error:
        return [], f"Drive devolvió una respuesta inválida: {error}"

def filter_purchases_for_cut(purchases, purchase_date, turno, payment_method):
    purchase_date = pd.to_datetime(purchase_date, errors="coerce")
    if pd.isna(purchase_date):
        return purchases.iloc[0:0].copy()

    purchases_for_cut = purchases[purchases["fecha_compra"] == purchase_date.date()].copy()
    purchases_for_cut = purchases_for_cut[
        purchases_for_cut["turno"].apply(normalize_shift) == normalize_shift(turno)
    ]
    return purchases_for_cut[
        purchases_for_cut["forma_pago"].astype(str).str.strip().str.casefold()
        == str(payment_method).strip().casefold()
    ].copy()

def filter_cash_purchases_for_cut(purchases, purchase_date, turno):
    return filter_purchases_for_cut(
        purchases,
        purchase_date,
        turno,
        "Caja registradora",
    )

def summarize_purchases_by_supplier(purchases):
    if purchases.empty:
        return []

    supplier = purchases["proveedor_detalle"].fillna("").astype(str).str.strip()
    provider_names = purchases["proveedor"].fillna("").astype(str).str.strip()
    supplier = supplier.where(supplier != "", provider_names).replace("", "Proveedor sin nombre")
    supplier_key = supplier.str.casefold()
    grouped_purchases = purchases.assign(
        _supplier=supplier,
        _supplier_key=supplier_key,
    )
    details = []
    for _, group in grouped_purchases.groupby("_supplier_key", sort=False):
        details.append({
            "proveedor": group["_supplier"].iloc[0],
            "precio_total": float(
                pd.to_numeric(group["precio_total"], errors="coerce").fillna(0).sum()
            ),
        })
    return details

def purchase_supplier_details_for_cut(row, snapshot_column, payment_method):
    snapshot = row.get(snapshot_column)
    if snapshot is not None and not pd.isna(snapshot) and str(snapshot).strip():
        details = json.loads(str(snapshot))
        if not isinstance(details, list) or not all(isinstance(item, dict) for item in details):
            raise ValueError(f"El detalle de compras {payment_method} guardado en el corte no es válido.")
        if not details or all("proveedor" in item for item in details):
            return details

    purchase_date = pd.to_datetime(row.get("fecha_corte"), errors="coerce")
    if pd.isna(purchase_date):
        return []
    purchases = filter_purchases_for_cut(
        load_purchases(),
        purchase_date.date(),
        row.get("turno", FIRST_SHIFT),
        payment_method,
    )
    return summarize_purchases_by_supplier(purchases)

def cash_cut_purchase_details(row):
    return purchase_supplier_details_for_cut(
        row,
        "detalle_compras_caja",
        "Caja registradora",
    )

def surtido_purchase_details_for_cut(row):
    return purchase_supplier_details_for_cut(
        row,
        "detalle_compras_surtido",
        "Surtido",
    )

def cash_cut_paid_expense(row):
    value = row.get("compras_caja_registradora")
    if value is None or pd.isna(value) or value == "":
        value = row.get("gastos_caja", 0)
    return 0 if pd.isna(value) or value == "" else float(value)

def cash_cut_daily_report_lines(row):
    snapshot = row.get("resumen_registros_dia")
    if snapshot is not None and not pd.isna(snapshot) and str(snapshot).strip():
        report = json.loads(str(snapshot))
        if not isinstance(report, list) or not all(isinstance(line, str) for line in report):
            raise ValueError("El resumen diario guardado en el corte no es válido.")
        legacy_merma_line = "Mermas: Sin registros; confirmar si no hubo merma."
        return [
            "Mermas: Sin registros" if line == legacy_merma_line else line
            for line in report
        ]

    report_date = pd.to_datetime(row.get("fecha_corte"), errors="coerce")
    if pd.isna(report_date):
        return [
            "REGISTROS DEL DÍA",
            "⚠️ No se pudo consultar la información: la fecha del corte no es válida.",
        ]
    report_date = report_date.date()
    turno = row.get("turno", FIRST_SHIFT)
    lines = ["REGISTROS DEL DÍA"]

    purchase_count = row.get("compras_registradas_turno")
    if purchase_count is None or pd.isna(purchase_count) or purchase_count == "":
        purchases = load_purchases()
        purchases_for_cut = purchases[
            (purchases["fecha_compra"] == report_date)
            & (purchases["turno"].apply(normalize_shift) == normalize_shift(turno))
        ]
        purchase_count = len(purchases_for_cut)
    purchase_count = int(purchase_count)
    if not purchase_count:
        lines.append("⚠️ Sin registros de compras; confirmar si no hubo compras.")

    production, production_error = load_production()
    production_day = production[production["fecha"] == report_date]
    if production_day.empty:
        if production_error:
            lines.append(
                "Producción: ⚠️ No se pudo verificar Google Sheets y no hay registro local."
            )
        else:
            lines.append(
                "Producción: ⚠️ NO SE INGRESÓ INFORMACIÓN DE LA PRODUCCIÓN DEL DÍA."
            )
    else:
        production_row = production_day.iloc[-1]
        production_values = []
        missing_production = 0
        for item in PRODUCTION_ITEMS:
            column = production_column_for_item(item)
            quantity = pd.to_numeric(
                pd.Series([production_row.get(column)]),
                errors="coerce",
            ).iloc[0]
            if pd.isna(quantity):
                missing_production += 1
            else:
                production_values.append((item, float(quantity)))

        if not production_values:
            lines.append(
                "Producción: ⚠️ Hay registro, pero no tiene cantidades capturadas."
            )
        elif all(quantity == 0 for _, quantity in production_values):
            lines.append(
                "Producción: Todo en 0; puede significar que no hubo producción "
                "o que falta completar el registro."
            )
        else:
            lines.append("Producción:")
            for item, quantity in production_values:
                if quantity:
                    lines.append(
                        f"  - {item['producto']}: {quantity:g} {item['unidad']}"
                    )
        if missing_production:
            lines.append(
                f"  ⚠️ Registro incompleto: faltan {missing_production} cantidades."
            )
    if production_error:
        lines.append(
            "⚠️ No se pudo consultar Google Sheets de producción; "
            "se muestran los datos disponibles localmente."
        )

    inventory, inventory_error = load_inventory()
    inventory_day = inventory[inventory["fecha"] == report_date]
    inventory_row = inventory_day.iloc[-1] if not inventory_day.empty else None
    for stage, label in [
        (INVENTORY_STAGES[0], "Inventario inicial"),
        (INVENTORY_STAGES[1], "Inventario final"),
    ]:
        if inventory_row is None:
            status = "Pendiente de registrar"
        else:
            stage_columns = [
                inventory_column_for_item(item, stage)
                for item in PRODUCTION_ITEMS
            ]
            values = pd.to_numeric(inventory_row[stage_columns], errors="coerce")
            recorded_count = int(values.notna().sum())
            if recorded_count == len(stage_columns):
                status = "Registrado"
            elif recorded_count:
                status = f"Incompleto ({recorded_count}/{len(stage_columns)} cantidades)"
            else:
                status = "Pendiente de registrar"
        if inventory_error:
            status += " (no se pudo verificar Google Sheets)"
        lines.append(f"{label}: {status}")
    if inventory_error:
        lines.append(
            "⚠️ Se muestran los datos de inventario disponibles localmente."
        )

    attendance, attendance_error = load_attendance()
    attendance_day = attendance[attendance["fecha"] == report_date]
    entries = []
    exits = []
    pending = []
    for _, record in attendance_day.iterrows():
        collaborator = str(record["colaborador"]).strip()
        entry = str(record["hora_entrada"]).strip()
        exit_time = str(record["hora_salida"]).strip()
        if entry and entry.lower() != "nan":
            entries.append(f"{collaborator} ({entry[:5]})")
        if exit_time and exit_time.lower() != "nan":
            exits.append(f"{collaborator} ({exit_time[:5]})")
        if not entry or entry.lower() == "nan" or not exit_time or exit_time.lower() == "nan":
            missing = []
            if not entry or entry.lower() == "nan":
                missing.append("entrada")
            if not exit_time or exit_time.lower() == "nan":
                missing.append("salida")
            pending.append(f"{collaborator} (sin {' y '.join(missing)})")
    lines.extend([
        "Asistencia:",
        f"  Entradas: {', '.join(entries) if entries else 'Sin registros'}",
        f"  Salidas: {', '.join(exits) if exits else 'Sin registros'}",
        f"  Pendiente: {'⚠️ ' if pending else ''}{'; '.join(pending) if pending else 'Ninguno'}",
    ])
    if attendance_error:
        lines.append(
            "⚠️ No se pudo consultar Google Sheets de asistencia; "
            "se muestran los datos disponibles localmente."
        )

    waste = load_waste()
    waste_day = waste[
        (waste["fecha"] == report_date)
        & (waste["tipo"].astype(str).str.strip().str.casefold() == "merma")
    ]
    if waste_day.empty:
        lines.append("Mermas: Sin registros")
    else:
        lines.append("Mermas: Sí")
        for _, record in waste_day.iterrows():
            lines.append(
                f"  - {record['producto']}: {record['cantidad']:g} {record['unidad']}"
            )

    return lines

def format_cash_cut_telegram_message(row, purchase_details=None):
    def amount(column, default=0):
        value = row.get(column, default)
        return 0 if pd.isna(value) or value == "" else float(value)

    if purchase_details is None:
        purchase_details = cash_cut_purchase_details(row)
    surtido_details = surtido_purchase_details_for_cut(row)
    surtido_total = sum(
        float(purchase.get("precio_total", 0) or 0)
        for purchase in surtido_details
    )

    fecha = str(row.get("fecha_corte", ""))
    venta_total = amount("venta_total")
    venta_terminal = amount("venta_terminal", row.get("venta_tarjeta", 0))
    venta_transferencia = amount("venta_transferencia")
    venta_efectivo = amount(
        "venta_efectivo",
        venta_total - venta_terminal - venta_transferencia,
    )
    diferencia = amount("sobrante_faltante")
    if diferencia > 0:
        resultado = f"Sobrante: {money_integer(diferencia)}"
    elif diferencia < 0:
        resultado = f"Faltante: {money_integer(abs(diferencia))}"
    else:
        resultado = "Caja cuadrada"

    turno = normalize_shift(row.get("turno"))
    lines = [
        f"CORTE DE CAJA - {fecha}",
        f"Turno: {turno}",
        f"Colaborador: {row.get('colaborador', row.get('empleado', ''))}",
        f"Dinero inicial: {money_integer(amount('dinero_inicial'))}",
        f"Venta total: {money_integer(venta_total)}",
        f"  Efectivo: {money_integer(venta_efectivo)}",
        f"  Terminal: {money_integer(venta_terminal)}",
        f"  Transferencias: {money_integer(venta_transferencia)}",
        f"Compras pagadas de caja: {money_integer(cash_cut_paid_expense(row))}",
        "Detalle de gastos por proveedor:",
    ]
    if purchase_details:
        for purchase in purchase_details:
            lines.append(
                f"  - {purchase.get('proveedor', 'Proveedor')}: "
                f"{money_integer(purchase.get('precio_total', 0))}"
            )
    else:
        lines.append("  Sin compras pagadas de caja.")
    purchase_count = row.get("compras_registradas_turno")
    if purchase_count is not None and not pd.isna(purchase_count) and purchase_count != "":
        lines.append(f"Compras registradas del turno: {int(purchase_count)}")
    lines.extend([
        f"Efectivo esperado: {money_integer(amount('efectivo_esperado'))}",
        f"Efectivo contado: {money_integer(amount('efectivo_contado'))}",
        resultado,
        f"Folio: {row.get('corte_id', '')}",
    ])
    note = str(row.get("nota", "")).strip()
    note_text = note[:500] if note and note.lower() != "nan" else "Sin nota"
    lines.append(f"Nota: {note_text}")
    lines.extend(["-" * 30, *cash_cut_daily_report_lines(row), "-" * 30])
    lines.extend([
        "-" * 30,
        "GASTOS TIPO SURTIDO",
        f"Total de gastos tipo Surtido: {money_integer(surtido_total)}",
    ])
    if surtido_details:
        for purchase in surtido_details:
            lines.append(
                f"  - {purchase.get('proveedor', 'Proveedor')}: "
                f"{money_integer(purchase.get('precio_total', 0))}"
            )
    else:
        lines.append("  Sin gastos tipo Surtido.")
    lines.append("-" * 30)
    return "\n".join(lines)

def send_telegram_photos(photos, bot_token, chat_id, caption=None):
    try:
        import json
        import requests
    except ImportError as error:
        return 0, f"Falta la librería para adjuntar fotos a Telegram: {error}"

    sent_count = 0
    for batch_start in range(0, len(photos), 10):
        photo_batch = photos[batch_start:batch_start + 10]
        try:
            if len(photo_batch) == 1:
                photo = photo_batch[0]
                data = {"chat_id": chat_id}
                if caption and batch_start == 0:
                    data["caption"] = caption
                response = requests.post(
                    f"https://api.telegram.org/bot{bot_token}/sendPhoto",
                    data=data,
                    files={
                        "photo": (
                            photo["name"],
                            photo["content"],
                            photo["mime_type"],
                        ),
                    },
                    timeout=60,
                )
            else:
                media_group = []
                file_uploads = {}
                for index, photo in enumerate(photo_batch):
                    attachment_name = f"photo{batch_start + index}"
                    item = {
                        "type": "photo",
                        "media": f"attach://{attachment_name}",
                    }
                    if caption and batch_start == 0 and index == 0:
                        item["caption"] = caption
                    media_group.append(item)
                    file_uploads[attachment_name] = (
                        photo["name"],
                        photo["content"],
                        photo["mime_type"],
                    )
                response = requests.post(
                    f"https://api.telegram.org/bot{bot_token}/sendMediaGroup",
                    data={
                        "chat_id": chat_id,
                        "media": json.dumps(media_group),
                    },
                    files=file_uploads,
                    timeout=60,
                )
            response.raise_for_status()
            result = response.json()
            if not result.get("ok"):
                raise ValueError(result.get("description", "Telegram rechazó las fotos."))
            sent_count += len(photo_batch)
        except (requests.RequestException, ValueError) as error:
            return sent_count, (
                f"Se adjuntaron {sent_count} de {len(photos)} fotos; "
                f"falló el envío de {photo_batch[0]['name']}: {error}"
            )
    return sent_count, f"Se adjuntaron {sent_count} foto(s) a Telegram."

def send_cash_cut_photos_to_telegram(row):
    telegram_config = get_streamlit_secret_section("telegram")
    if telegram_config is None:
        return False, "Configura [telegram] en Streamlit Secrets para enviar las fotos."
    bot_token = str(telegram_config.get("bot_token", "")).strip()
    chat_id = str(telegram_config.get("chat_id", "")).strip()
    if not bot_token or not chat_id:
        return False, "Completa bot_token y chat_id en la sección [telegram] de Streamlit Secrets."

    purchase_date = pd.to_datetime(row.get("fecha_corte"), errors="coerce")
    if pd.isna(purchase_date):
        return False, "La fecha del corte no es válida; no se pudieron buscar fotos."
    photos, photos_error = load_purchase_evidence_for_telegram(
        purchase_date.date(),
        row.get("turno", FIRST_SHIFT),
    )
    if photos_error:
        return False, photos_error
    if not photos:
        return False, "No hay fotos de evidencias guardadas para la fecha de este corte."

    sent_count, result = send_telegram_photos(photos, bot_token, chat_id)
    return sent_count == len(photos), result

def split_telegram_message(message):
    chunks = []
    remaining = message
    while remaining:
        if len(remaining) <= 4000:
            chunks.append(remaining)
            break
        split_at = remaining.rfind("\n", 0, 4000)
        if split_at <= 0:
            split_at = 4000
        else:
            split_at += 1
        chunks.append(remaining[:split_at])
        remaining = remaining[split_at:]
    return chunks

def send_cash_cut_to_telegram(row):
    telegram_config = get_streamlit_secret_section("telegram")
    if telegram_config is None:
        return False, "Configura [telegram] en Streamlit Secrets para enviar el corte."
    bot_token = str(telegram_config.get("bot_token", "")).strip()
    chat_id = str(telegram_config.get("chat_id", "")).strip()
    if not bot_token or not chat_id:
        return False, "Completa bot_token y chat_id en la sección [telegram] de Streamlit Secrets."

    try:
        import requests
    except ImportError as error:
        return False, f"Falta la librería requests para enviar a Telegram: {error}"

    message = format_cash_cut_telegram_message(row)
    text_chunks = split_telegram_message(message)

    def send_text_summary():
        for index, text_chunk in enumerate(text_chunks, start=1):
            try:
                response = requests.post(
                    f"https://api.telegram.org/bot{bot_token}/sendMessage",
                    data={"chat_id": chat_id, "text": text_chunk},
                    timeout=30,
                )
                response.raise_for_status()
                result = response.json()
                if not result.get("ok"):
                    return False, (
                        f"Telegram rechazó el mensaje {index} de {len(text_chunks)}: "
                        f"{result.get('description', 'error desconocido')}."
                    )
            except requests.RequestException as error:
                return False, f"No se pudo enviar el corte a Telegram: {error}"
            except ValueError as error:
                return False, f"Telegram devolvió una respuesta inválida: {error}"
        if len(text_chunks) > 1:
            return True, f"Resumen enviado a Telegram en {len(text_chunks)} mensajes."
        return True, "Resumen enviado a Telegram como mensaje."

    purchase_date = pd.to_datetime(row.get("fecha_corte"), errors="coerce")
    if pd.isna(purchase_date):
        sent, result = send_text_summary()
        if sent:
            return True, "Resumen enviado a Telegram; no se pudieron buscar fotos por fecha inválida."
        return False, result
    photos, photos_error = load_purchase_evidence_for_telegram(
        purchase_date.date(),
        row.get("turno", FIRST_SHIFT),
    )
    if photos_error:
        sent, result = send_text_summary()
        if sent:
            return True, f"Resumen enviado a Telegram, pero no se pudieron adjuntar fotos: {photos_error}"
        return False, f"{result} Error adicional al leer las fotos: {photos_error}"
    if not photos:
        if cash_cut_paid_expense(row) > 0:
            message += "\n⚠️ No se subió evidencia fotográfica de las compras."
            text_chunks = split_telegram_message(message)
        return send_text_summary()

    if len(message) > 1024:
        sent, result = send_text_summary()
        if not sent:
            return False, result
        sent_count, photos_result = send_telegram_photos(
            photos,
            bot_token,
            chat_id,
        )
        if sent_count == len(photos):
            return True, f"{result} {photos_result}"
        if sent_count:
            return True, f"{result} Resumen enviado con fotos parciales. {photos_result}"
        return True, f"{result}, pero no se pudieron adjuntar fotos: {photos_result}"

    sent_count, photos_result = send_telegram_photos(
        photos,
        bot_token,
        chat_id,
        caption=message,
    )
    if sent_count == len(photos):
        return True, f"Resumen enviado como pie de foto. {photos_result}"
    if sent_count:
        return True, f"Resumen enviado con fotos parciales. {photos_result}"
    sent, result = send_text_summary()
    if sent:
        return True, f"Resumen enviado como texto, pero no se pudieron adjuntar fotos: {photos_result}"
    return False, f"{result} Tampoco se pudieron adjuntar fotos: {photos_result}"

def build_ticket_cliente(order_id, customer_name, payment_method, order_type, cart, total, empleado):
    now = now_cdmx()
    lines = [
        "LA FLAUTERIA",
        "Centro de Apan, Hidalgo",
        "-" * 32,
        f"Pedido: {order_id}",
        f"Fecha: {now.strftime('%d/%m/%Y %H:%M')}",
    ]
    if customer_name:
        lines.append(f"Cliente: {customer_name}")
    if order_type:
        lines.append(f"Tipo: {order_type}")
    if empleado:
        lines.append(f"Atendio: {empleado}")
    lines.append("-" * 32)

    for item in cart:
        lines.append(f"{item['cantidad']} x {item['producto']}")
        mod_summary = summarize_modifiers(item["modificadores"])
        if mod_summary:
            for chunk in mod_summary.split(" | "):
                lines.append(f"  {chunk}")
        if item["notas"]:
            lines.append(f"  Nota: {item['notas']}")
        lines.append(f"  {money(item['precio_unitario'])} c/u = {money(item['total'])}")
        lines.append("")

    lines.extend(["-" * 32, f"TOTAL: {money(total)}", f"Pago: {payment_method}", "-" * 32, "Gracias por tu compra!", "Te esperamos pronto"])
    return "\n".join(lines)

def build_ticket_cocina(order_id, customer_name, order_type, cart):
    now = now_cdmx()
    lines = [
        "TICKET COCINA",
        "-" * 32,
        f"Pedido: {order_id}",
        f"Hora: {now.strftime('%H:%M')}",
    ]
    if customer_name:
        lines.append(f"Cliente: {customer_name}")
    if order_type:
        lines.append(f"Tipo: {order_type}")
    lines.append("-" * 32)

    for item in cart:
        lines.append(f"{item['cantidad']} x {item['producto']}")
        mod_summary = summarize_modifiers(item["modificadores"])
        if mod_summary:
            for chunk in mod_summary.split(" | "):
                lines.append(f"  {chunk}")
        if item["notas"]:
            lines.append(f"  Nota: {item['notas']}")
        lines.append("")
    return "\n".join(lines)

def save_order(order_id, customer_name, payment_method, order_type, cart, total, empleado):
    now = now_cdmx()
    rows = []
    for item in cart:
        mods = item["modificadores"]
        analytics_counts = get_item_analytics_counts(item)
        row = {
            "fecha_hora": now.strftime("%Y-%m-%d %H:%M:%S"),
            "fecha": now.strftime("%Y-%m-%d"),
            "hora": now.strftime("%H:%M:%S"),
            "pedido_id": order_id,
            "cliente": customer_name,
            "empleado": empleado,
            "tipo_pedido": order_type,
            "estado": "Pendiente",
            "cancelado": "No",
            "motivo_cancelacion": "",
            "cancelado_por": "",
            "fecha_cancelacion": "",
            "producto_id": item.get("producto_id", slug(item["producto"])),
            "producto": item["producto"],
            "categoria": item["categoria"],
            "cantidad": item["cantidad"],
            "precio_unitario": item["precio_unitario"],
            "total_producto": item["total"],
            "metodo_pago": payment_method,
            "total_pedido": total,
            "modificadores": summarize_modifiers(mods),
            "sabor_1": mods.get("Sabor 1", ""),
            "sabor_2": mods.get("Sabor 2", ""),
            "bebida": mods.get("Bebida", ""),
            "sabor": mods.get("Sabor", ""),
            "presentacion": mods.get("Presentacion", ""),
            "salsa": mods.get("Salsa", ""),
            "quitar": ", ".join(mods.get("Quitar", [])) if isinstance(mods.get("Quitar", []), list) else "",
            "persona_flautas": mods.get("Persona", ""),
            "detalle_flautas": mods.get("Flautas", ""),
            "notas": item["notas"],
        }
        row.update(analytics_counts)
        rows.append(row)

    df_new = pd.DataFrame(rows)
    if ORDERS_FILE.exists():
        df_old = pd.read_csv(ORDERS_FILE)
        df = pd.concat([df_old, df_new], ignore_index=True)
    else:
        df = df_new
    df.to_csv(ORDERS_FILE, index=False, encoding="utf-8-sig")

def load_orders(include_cancelled=True):
    if not ORDERS_FILE.exists():
        return pd.DataFrame()
    df = pd.read_csv(ORDERS_FILE)
    if df.empty:
        return df

    required_cols = [
        "fecha_hora", "fecha", "hora", "pedido_id", "cliente", "empleado", "tipo_pedido", "estado",
        "cancelado", "motivo_cancelacion", "cancelado_por", "fecha_cancelacion", "producto_id", "producto",
        "categoria", "cantidad", "precio_unitario", "total_producto", "metodo_pago",
        "total_pedido", "modificadores", "sabor_1", "sabor_2", "bebida", "sabor",
        "presentacion", "salsa", "quitar", "persona_flautas", "detalle_flautas", "notas"
    ] + NUMERIC_ANALYTICS_COLS

    for col in required_cols:
        if col not in df.columns:
            if col == "estado":
                df[col] = "Pendiente"
            elif col == "cancelado":
                df[col] = "No"
            elif col in NUMERIC_ANALYTICS_COLS:
                df[col] = 0
            else:
                df[col] = ""

    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce").dt.date
    df["fecha_hora"] = pd.to_datetime(df["fecha_hora"], errors="coerce")
    for col in ["cantidad", "precio_unitario", "total_producto", "total_pedido"] + NUMERIC_ANALYTICS_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Compatibilidad con ventas anteriores
    for idx, row in df.iterrows():
        if sum(float(row.get(col, 0)) for col in NUMERIC_ANALYTICS_COLS) == 0 and row.get("cancelado", "No") != "Si":
            fake_item = {
                "producto_id": row.get("producto_id", ""),
                "producto": row.get("producto", ""),
                "tipo": "",
                "cantidad": int(row.get("cantidad", 0)),
                "modificadores": {
                    "Sabor 1": row.get("sabor_1", ""),
                    "Sabor 2": row.get("sabor_2", ""),
                    "Bebida": row.get("bebida", ""),
                    "Sabor": row.get("sabor", ""),
                }
            }
            counts = get_item_analytics_counts(fake_item)
            for col, val in counts.items():
                df.at[idx, col] = val

    if not include_cancelled:
        df = df[df["cancelado"].astype(str) != "Si"].copy()

    return df

def save_orders_df(df):
    df_out = df.copy()
    if "fecha" in df_out.columns:
        df_out["fecha"] = df_out["fecha"].astype(str)
    if "fecha_hora" in df_out.columns:
        df_out["fecha_hora"] = df_out["fecha_hora"].astype(str)
    df_out.to_csv(ORDERS_FILE, index=False, encoding="utf-8-sig")

def cancel_order(pedido_id, motivo, empleado):
    df = load_orders(include_cancelled=True)
    if df.empty:
        return False
    mask = df["pedido_id"].astype(str) == str(pedido_id)
    if not mask.any():
        return False
    df.loc[mask, "estado"] = "Cancelado"
    df.loc[mask, "cancelado"] = "Si"
    df.loc[mask, "motivo_cancelacion"] = motivo
    df.loc[mask, "cancelado_por"] = empleado
    df.loc[mask, "fecha_cancelacion"] = now_cdmx().strftime("%Y-%m-%d %H:%M:%S")
    save_orders_df(df)
    return True

def update_order_status(pedido_id, estado):
    df = load_orders(include_cancelled=True)
    if df.empty:
        return False
    mask = df["pedido_id"].astype(str) == str(pedido_id)
    if not mask.any():
        return False
    df.loc[mask, "estado"] = estado
    if estado == "Cancelado":
        df.loc[mask, "cancelado"] = "Si"
    save_orders_df(df)
    return True

def load_expenses():
    cols = ["fecha_hora", "fecha", "concepto", "monto", "tipo", "empleado", "nota"]
    if not EXPENSES_FILE.exists():
        return pd.DataFrame(columns=cols)
    df = pd.read_csv(EXPENSES_FILE)
    for col in cols:
        if col not in df.columns:
            df[col] = ""
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce").dt.date
    df["monto"] = pd.to_numeric(df["monto"], errors="coerce").fillna(0)
    return df

def add_expense(fecha_value, concepto, monto, tipo, empleado, nota):
    df = load_expenses()
    row = {
        "fecha_hora": now_cdmx().strftime("%Y-%m-%d %H:%M:%S"),
        "fecha": fecha_value.strftime("%Y-%m-%d"),
        "concepto": concepto,
        "monto": float(monto),
        "tipo": tipo,
        "empleado": empleado,
        "nota": nota,
    }
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(EXPENSES_FILE, index=False, encoding="utf-8-sig")

def load_cash_cuts():
    cols = [
        "corte_id", "fecha_corte", "turno", "fecha_hora", "empleado", "colaborador",
        "dinero_inicial", "venta_total", "venta_efectivo", "venta_transferencia",
        "venta_tarjeta", "venta_terminal", "gastos_caja", "compras_caja_registradora",
        "compras_registradas_turno", "detalle_compras_caja", "detalle_compras_surtido",
        "resumen_registros_dia",
        "efectivo_esperado", "efectivo_contado", "sobrante_faltante", "nota",
        "sincronizado_gsheets", "telegram_estado",
    ]
    if not CASH_CUTS_FILE.exists():
        return pd.DataFrame(columns=cols)
    df = pd.read_csv(CASH_CUTS_FILE)
    legacy_columns = set(df.columns)
    for col in cols:
        if col not in df.columns:
            df[col] = ""
    missing_ids = df["corte_id"].isna() | df["corte_id"].astype(str).str.strip().eq("")
    for row_index in df.index[missing_ids]:
        df.at[row_index, "corte_id"] = f"LEGACY-{row_index + 1}-{df.at[row_index, 'fecha_corte']}"
    if "colaborador" not in legacy_columns and "empleado" in legacy_columns:
        df["colaborador"] = df["empleado"]
    if "venta_terminal" not in legacy_columns and "venta_tarjeta" in legacy_columns:
        df["venta_terminal"] = df["venta_tarjeta"]
    if "sincronizado_gsheets" not in legacy_columns:
        df["sincronizado_gsheets"] = "Si"
    df["turno"] = df["turno"].apply(normalize_shift)
    df["telegram_estado"] = (
        df["telegram_estado"]
        .fillna("No enviado")
        .astype(str)
        .replace("", "No enviado")
    )
    for col in ["dinero_inicial", "venta_total", "venta_efectivo", "venta_transferencia", "venta_tarjeta",
                "venta_terminal", "gastos_caja", "efectivo_esperado", "efectivo_contado",
                "sobrante_faltante"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    df["compras_caja_registradora"] = pd.to_numeric(
        df["compras_caja_registradora"],
        errors="coerce",
    )
    return df

def load_owner_finance_settings():
    if not OWNER_FINANCE_FILE.exists():
        return {
            "fecha_inicio": today_cdmx(),
            "saldo_inicial_banco": 0.0,
            "saldo_inicial_caja_fuerte": 0.0,
        }

    settings = pd.read_csv(OWNER_FINANCE_FILE)
    if settings.empty:
        raise ValueError("El archivo de saldos iniciales de finanzas está vacío.")
    row = settings.iloc[0]
    start_date = pd.to_datetime(row.get("fecha_inicio"), errors="coerce")
    if pd.isna(start_date):
        raise ValueError("La fecha inicial guardada para finanzas no es válida.")
    if start_date.date() > today_cdmx():
        raise ValueError("La fecha inicial guardada para finanzas está en el futuro.")
    result = {
        "fecha_inicio": start_date.date(),
        "saldo_inicial_banco": float(row.get("saldo_inicial_banco", 0)),
        "saldo_inicial_caja_fuerte": float(row.get("saldo_inicial_caja_fuerte", 0)),
    }
    if any(
        not math.isfinite(value) or value < 0
        for key, value in result.items()
        if key != "fecha_inicio"
    ):
        raise ValueError("Los saldos iniciales guardados deben ser números no negativos.")
    return result

def save_owner_finance_settings(fecha_inicio, saldo_inicial_banco, saldo_inicial_caja_fuerte):
    if fecha_inicio > today_cdmx():
        raise ValueError("La fecha inicial no puede estar en el futuro.")
    balances = [float(saldo_inicial_banco), float(saldo_inicial_caja_fuerte)]
    if any(not math.isfinite(value) or value < 0 for value in balances):
        raise ValueError("Los saldos iniciales deben ser números no negativos.")
    pd.DataFrame([{
        "fecha_inicio": fecha_inicio.isoformat(),
        "saldo_inicial_banco": balances[0],
        "saldo_inicial_caja_fuerte": balances[1],
    }]).to_csv(OWNER_FINANCE_FILE, index=False, encoding="utf-8-sig")

def load_owner_cash_withdrawals():
    columns = ["fecha", "monto"]
    if not OWNER_CASH_WITHDRAWALS_FILE.exists():
        return pd.DataFrame(columns=columns)
    withdrawals = pd.read_csv(OWNER_CASH_WITHDRAWALS_FILE)
    for column in columns:
        if column not in withdrawals.columns:
            withdrawals[column] = ""
    withdrawals = withdrawals[columns].copy()
    withdrawals["fecha"] = pd.to_datetime(withdrawals["fecha"], errors="coerce").dt.date
    withdrawals["monto"] = pd.to_numeric(withdrawals["monto"], errors="coerce")
    if withdrawals["fecha"].isna().any() or withdrawals["monto"].isna().any():
        raise ValueError("Hay retiros de caja fuerte con fecha o monto no válidos.")
    if (withdrawals["monto"] < 0).any() or withdrawals["fecha"].duplicated().any():
        raise ValueError("Los retiros deben ser no negativos y solo puede haber uno por fecha.")
    return withdrawals

def save_owner_cash_withdrawal(fecha, monto):
    monto = float(monto)
    if fecha > today_cdmx():
        raise ValueError("La fecha del retiro no puede estar en el futuro.")
    if not math.isfinite(monto) or monto < 0:
        raise ValueError("El retiro debe ser un monto no negativo.")
    withdrawals = load_owner_cash_withdrawals()
    withdrawals = withdrawals[withdrawals["fecha"] != fecha]
    withdrawals = pd.concat([
        withdrawals,
        pd.DataFrame([{"fecha": fecha, "monto": monto}]),
    ], ignore_index=True)
    withdrawals["fecha"] = withdrawals["fecha"].apply(
        lambda value: value.isoformat() if isinstance(value, date) else str(value)
    )
    withdrawals.to_csv(OWNER_CASH_WITHDRAWALS_FILE, index=False, encoding="utf-8-sig")

def build_owner_finance_daily(settings, withdrawals):
    start_date = settings["fecha_inicio"]
    end_date = today_cdmx()
    dates = pd.date_range(start_date, end_date, freq="D")
    if len(dates) == 0:
        return pd.DataFrame()

    purchases = load_purchases()
    if not purchases.empty:
        purchase_dates = pd.to_datetime(purchases["fecha_compra"], errors="coerce").dt.date
        surtido = purchases[
            purchases["forma_pago"].astype(str).str.strip().str.casefold() == "surtido"
        ].copy()
        surtido["_fecha"] = purchase_dates.loc[surtido.index]
        surtido = surtido[
            surtido["_fecha"].ge(start_date) & surtido["_fecha"].le(end_date)
        ]
        purchases_by_day = pd.to_numeric(surtido["precio_total"], errors="coerce").fillna(0).groupby(
            surtido["_fecha"]
        ).sum().to_dict()
    else:
        purchases_by_day = {}

    cuts = load_cash_cuts()
    bank_deposits = {}
    if not cuts.empty:
        cuts = cuts.copy()
        cuts["_fecha"] = pd.to_datetime(cuts["fecha_corte"], errors="coerce").dt.date
        cuts["_fecha_hora"] = pd.to_datetime(cuts["fecha_hora"], errors="coerce")
        cuts["_orden_turno"] = cuts["turno"].apply(
            lambda shift: 1 if normalize_shift(shift) == SECOND_SHIFT else 0
        )
        cuts = cuts[
            cuts["_fecha"].notna()
            & cuts["_fecha"].ge(start_date)
            & cuts["_fecha"].le(end_date)
        ].sort_values(["_fecha", "_fecha_hora", "_orden_turno"], na_position="last")
        latest_cuts = cuts.drop_duplicates("_fecha", keep="last")
        for _, cut in latest_cuts.iterrows():
            terminal = pd.to_numeric(
                cut.get("venta_terminal", cut.get("venta_tarjeta", 0)),
                errors="coerce",
            )
            transfer = pd.to_numeric(cut.get("venta_transferencia", 0), errors="coerce")
            terminal = 0.0 if pd.isna(terminal) else float(terminal)
            transfer = 0.0 if pd.isna(transfer) else float(transfer)
            bank_deposits[cut["_fecha"]] = {
                "monto": float(
                    (Decimal(str(terminal)) * Decimal("0.955")).quantize(
                        Decimal("0.01"),
                        rounding=ROUND_HALF_UP,
                    )
                    + Decimal(str(transfer))
                ),
                "turno": normalize_shift(cut["turno"]),
            }

    withdrawal_by_day = dict(zip(withdrawals["fecha"], withdrawals["monto"]))
    safe_balance = float(settings["saldo_inicial_caja_fuerte"])
    bank_balance = float(settings["saldo_inicial_banco"])
    rows = []
    for timestamp in dates:
        current_date = timestamp.date()
        purchase_total = float(purchases_by_day.get(current_date, 0))
        withdrawal = float(withdrawal_by_day.get(current_date, 0))
        bank_deposit = bank_deposits.get(current_date, {"monto": 0.0, "turno": ""})
        safe_opening = safe_balance
        bank_opening = bank_balance
        safe_balance = round(safe_balance - purchase_total + withdrawal, 2)
        bank_balance = round(bank_balance + bank_deposit["monto"], 2)
        rows.append({
            "Fecha": current_date,
            "Caja fuerte al inicio": safe_opening,
            "Compras surtido": purchase_total,
            "Retiro de caja al final del día": withdrawal,
            "Caja fuerte al final": safe_balance,
            "Banco al inicio": bank_opening,
            "Depósito neto del último corte": bank_deposit["monto"],
            "Turno del corte usado": bank_deposit["turno"],
            "Banco al final": bank_balance,
        })
    return pd.DataFrame(rows)

def build_owner_finance_chart(daily):
    chart_data = daily.sort_values("Fecha").copy()
    chart_data["Fecha"] = pd.to_datetime(chart_data["Fecha"])
    chart_data["Total en resguardo"] = (
        chart_data["Caja fuerte al final"] + chart_data["Banco al final"]
    )
    chart_data.rename(
        columns={"Total en resguardo": "Total (banco + caja fuerte)"},
        inplace=True,
    )
    date_axis = alt.X(
        "Fecha:T",
        title="Fecha",
        axis=alt.Axis(format="%d/%m", labelAngle=-35),
    )
    expenses = alt.Chart(chart_data).mark_bar(color="#E9963D", opacity=0.8).encode(
        x=date_axis,
        y=alt.Y(
            "Compras surtido:Q",
            title="Gasto de surtido ($)",
            axis=alt.Axis(orient="right", format="$,.0f"),
        ),
        tooltip=[
            alt.Tooltip("Fecha:T", title="Fecha", format="%d/%m/%Y"),
            alt.Tooltip("Compras surtido:Q", title="Gasto de surtido", format="$,.2f"),
        ],
    )
    balances_data = chart_data.melt(
        id_vars=["Fecha"],
        value_vars=[
            "Caja fuerte al final",
            "Banco al final",
            "Total (banco + caja fuerte)",
        ],
        var_name="Cuenta",
        value_name="Saldo",
    )
    balances = alt.Chart(balances_data).mark_line(point=True).encode(
        x=date_axis,
        y=alt.Y(
            "Saldo:Q",
            title="Saldos ($)",
            axis=alt.Axis(format="$,.0f"),
        ),
        color=alt.Color(
            "Cuenta:N",
            title="Saldo al cierre",
            scale=alt.Scale(
                domain=[
                    "Caja fuerte al final",
                    "Banco al final",
                    "Total (banco + caja fuerte)",
                ],
                range=["#315C8A", "#36A38A", "#7B4F9D"],
            ),
        ),
        tooltip=[
            alt.Tooltip("Fecha:T", title="Fecha", format="%d/%m/%Y"),
            alt.Tooltip("Cuenta:N", title="Saldo"),
            alt.Tooltip("Saldo:Q", title="Monto", format="$,.2f"),
        ],
    )
    return (
        alt.layer(expenses, balances)
        .resolve_scale(y="independent")
        .properties(height=360)
        .interactive()
    )

def add_cash_cut(row):
    df = load_cash_cuts()
    row = dict(row)
    row["turno"] = normalize_shift(row.get("turno"))
    row.setdefault("sincronizado_gsheets", "No")
    row.setdefault("telegram_estado", "Pendiente")
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(CASH_CUTS_FILE, index=False, encoding="utf-8-sig")
    gs_ok, gs_msg = append_cash_cut_to_gsheets(row)
    if gs_ok:
        df.loc[df["corte_id"].astype(str) == str(row["corte_id"]), "sincronizado_gsheets"] = "Si"
        df.to_csv(CASH_CUTS_FILE, index=False, encoding="utf-8-sig")
    return gs_ok, gs_msg

def update_cash_cut_telegram_status(corte_id, status, turno=FIRST_SHIFT):
    dataframe = load_cash_cuts()
    matching = dataframe["corte_id"].astype(str).str.strip() == str(corte_id).strip()
    if matching.sum() != 1:
        return False, f"No se encontró un corte único con el ID {corte_id}."

    dataframe.loc[matching, "telegram_estado"] = status
    dataframe.to_csv(CASH_CUTS_FILE, index=False, encoding="utf-8-sig")
    worksheet, error = get_cash_cuts_worksheet()
    if worksheet is None:
        return False, f"Estado guardado localmente, pero no en Google Sheets: {error}"
    try:
        values = worksheet.get_all_values()
        headers = [str(value).strip() for value in (values[0] if values else [])]
        prefix = cash_cut_sheet_prefix(turno)
        id_column = f"{prefix}_corte_id"
        status_column = f"{prefix}_telegram_estado"
        if id_column not in headers or status_column not in headers:
            return False, "No se encontró la columna de estado de Telegram en Google Sheets."
        id_index = headers.index(id_column)
        rows = [
            row_number
            for row_number, row in enumerate(values[1:], start=2)
            if len(row) > id_index and str(row[id_index]).strip() == str(corte_id).strip()
        ]
        if len(rows) != 1:
            return False, f"No se encontró una fila única para actualizar Telegram del corte {corte_id}."
        status_column_letter = column_number_to_letters(headers.index(status_column) + 1)
        worksheet.update(
            f"{status_column_letter}{rows[0]}",
            [[status]],
            value_input_option="RAW",
        )
        return True, "Estado de Telegram actualizado en Google Sheets."
    except Exception as error:
        return False, f"Telegram se actualizó localmente, pero falló el estado en Google Sheets: {error}"

def delete_cash_cut(corte_id):
    df = load_cash_cuts()
    matching = df["corte_id"].astype(str).str.strip() == str(corte_id).strip()
    if matching.sum() != 1:
        return False, f"No se encontró un corte único con el ID {corte_id}; no se hizo ningún cambio."

    cut = df.loc[matching].iloc[0]
    legacy_cut = str(corte_id).startswith("LEGACY-")
    already_synced = str(cut["sincronizado_gsheets"]).strip().lower() == "si"
    should_check_sheet = already_synced and not legacy_cut
    if not legacy_cut:
        if not should_check_sheet:
            try:
                config = load_gsheets_config()
            except ValueError as error:
                return False, f"No se pudo validar la configuración de Google Sheets: {error}"
            should_check_sheet = bool(config.get("enabled")) and bool(
                str(config.get("sheet_id_or_url", "")).strip()
            )
        if should_check_sheet:
            gs_ok, gs_msg = delete_cash_cut_from_gsheets(
                corte_id,
                cut.get("turno", FIRST_SHIFT),
            )
            if not gs_ok:
                return False, gs_msg

    df = df.loc[~matching].copy()
    df.to_csv(CASH_CUTS_FILE, index=False, encoding="utf-8-sig")
    if should_check_sheet:
        return True, "Corte eliminado del historial local y de Google Sheets."
    return True, "Corte eliminado del historial local; no estaba sincronizado con Google Sheets."

def sync_pending_cash_cuts_to_gsheets():
    df = load_cash_cuts()
    if df.empty:
        return 0, "No hay cortes guardados para sincronizar."
    pending = df["sincronizado_gsheets"].astype(str).str.strip().str.lower() != "si"
    if not pending.any():
        return 0, "No hay cortes pendientes de Google Sheets."
    synced_count = 0
    for idx in df.index[pending]:
        row = df.loc[idx].to_dict()
        gs_ok, gs_msg = append_cash_cut_to_gsheets(row)
        if not gs_ok:
            df.to_csv(CASH_CUTS_FILE, index=False, encoding="utf-8-sig")
            return synced_count, gs_msg
        df.at[idx, "sincronizado_gsheets"] = "Si"
        synced_count += 1
    df.to_csv(CASH_CUTS_FILE, index=False, encoding="utf-8-sig")
    return synced_count, f"Se sincronizaron {synced_count} cortes a Google Sheets."

def load_waste():
    cols = ["fecha_hora", "fecha", "tipo", "producto", "cantidad", "unidad", "empleado", "nota"]
    if not WASTE_FILE.exists():
        return pd.DataFrame(columns=cols)
    df = pd.read_csv(WASTE_FILE)
    for col in cols:
        if col not in df.columns:
            df[col] = ""
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce").dt.date
    df["cantidad"] = pd.to_numeric(df["cantidad"], errors="coerce").fillna(0)
    return df

def add_waste(fecha_value, tipo, producto, cantidad, unidad, empleado, nota):
    df = load_waste()
    row = {
        "fecha_hora": now_cdmx().strftime("%Y-%m-%d %H:%M:%S"),
        "fecha": fecha_value.strftime("%Y-%m-%d"),
        "tipo": tipo,
        "producto": producto,
        "cantidad": int(cantidad),
        "unidad": unidad,
        "empleado": empleado,
        "nota": nota,
    }
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(WASTE_FILE, index=False, encoding="utf-8-sig")

def load_local_records(file_path, columns):
    if not file_path.exists():
        return pd.DataFrame(columns=columns)
    dataframe = pd.read_csv(file_path)
    for column in columns:
        if column not in dataframe.columns:
            dataframe[column] = ""
    return dataframe[columns].copy()

@st.cache_data(ttl=60, show_spinner=False)
def read_production_sheet_records():
    worksheet, error = get_production_worksheet()
    if error:
        return [], error
    try:
        return worksheet.get_all_records(), None
    except Exception as error:
        return [], f"Error leyendo la hoja de producción: {error}"

@st.cache_data(ttl=60, show_spinner=False)
def read_inventory_sheet_records():
    worksheet, error = get_inventory_worksheet()
    if error:
        return [], error
    try:
        return worksheet.get_all_records(), None
    except Exception as error:
        return [], f"Error leyendo la hoja de inventario: {error}"

@st.cache_data(ttl=60, show_spinner=False)
def read_attendance_sheet_records():
    worksheet, error = get_attendance_worksheet()
    if error:
        return [], error
    try:
        return worksheet.get_all_records(), None
    except Exception as error:
        return [], f"Error leyendo la hoja de checador: {error}"

@st.cache_data(ttl=60, show_spinner=False)
def read_fidelity_sheet_records():
    worksheet, error = get_fidelity_worksheet()
    if error:
        return [], error
    try:
        return worksheet.get_all_records(), None
    except Exception as error:
        return [], f"Error leyendo la hoja de fidelización: {error}"

@st.cache_data(ttl=60, show_spinner=False)
def read_kyte_recipe_sheet_records():
    worksheet, error = get_kyte_recipes_worksheet()
    if error:
        return [], error
    try:
        return worksheet.get_all_records(), None
    except Exception as error:
        return [], f"Error leyendo el catálogo de gramajes: {error}"

def internal_consumption_config(kind):
    if kind == "producto_final":
        return (
            INTERNAL_FINAL_CONSUMPTION_FILE,
            INTERNAL_FINAL_CONSUMPTION_WORKSHEET_NAME,
            INTERNAL_FINAL_CONSUMPTION_SHEET_COLUMNS,
        )
    if kind == "preparado":
        return (
            INTERNAL_PREPARED_CONSUMPTION_FILE,
            INTERNAL_PREPARED_CONSUMPTION_WORKSHEET_NAME,
            INTERNAL_PREPARED_CONSUMPTION_SHEET_COLUMNS,
        )
    raise ValueError(f"Tipo de consumo interno no reconocido: {kind}")

@st.cache_data(ttl=60, show_spinner=False)
def read_internal_consumption_sheet_records(worksheet_name, columns):
    worksheet, error = get_named_gsheets_worksheet(
        INTERNAL_CONSUMPTION_SHEET_URL,
        worksheet_name,
        columns,
    )
    if error:
        return [], error
    try:
        return worksheet.get_all_records(), None
    except Exception as error:
        return [], f"Error leyendo {worksheet_name} en Google Sheets: {error}"

def load_internal_consumption(kind):
    file_path, worksheet_name, columns = internal_consumption_config(kind)
    local_columns = columns + ["sincronizado_gsheets"]
    local = load_local_records(file_path, local_columns)
    sheet_records, error = read_internal_consumption_sheet_records(
        worksheet_name,
        columns,
    )
    sheet = pd.DataFrame(sheet_records)
    for column in local_columns:
        if column not in sheet.columns:
            sheet[column] = ""
    sheet["sincronizado_gsheets"] = "Si"
    dataframe = pd.concat(
        [sheet[local_columns], local],
        ignore_index=True,
    ).drop_duplicates(subset=["consumo_id"], keep="last")
    dataframe["fecha"] = pd.to_datetime(dataframe["fecha"], errors="coerce").dt.date
    dataframe["colaborador"] = (
        dataframe["colaborador"].fillna("").astype(str).str.strip()
    )
    dataframe["registrado_por"] = (
        dataframe["registrado_por"].fillna("").astype(str).str.strip()
    )
    dataframe["sincronizado_gsheets"] = (
        dataframe["sincronizado_gsheets"].fillna("No").astype(str).str.strip()
    )
    if kind == "producto_final":
        numeric_columns = ["cantidad", "monto_unitario", "monto_total"]
        dataframe["producto_final"] = (
            dataframe["producto_final"].fillna("").astype(str).str.strip()
        )
    else:
        numeric_columns = ["cantidad"]
        for column in ["insumo_preparado", "detalle", "unidad"]:
            dataframe[column] = dataframe[column].fillna("").astype(str).str.strip()
    for column in numeric_columns:
        dataframe[column] = pd.to_numeric(dataframe[column], errors="coerce")
    dataframe = dataframe[
        dataframe["consumo_id"].fillna("").astype(str).str.strip().ne("")
        & dataframe["fecha"].notna()
        & dataframe["colaborador"].ne("")
        & dataframe["cantidad"].gt(0)
    ].copy()
    if kind == "producto_final":
        dataframe = dataframe[dataframe["producto_final"].ne("")].copy()
    else:
        dataframe = dataframe[dataframe["insumo_preparado"].ne("")].copy()
    return dataframe[local_columns], error

def upsert_internal_consumption_records(worksheet, records, columns):
    values = worksheet.get_all_values()
    headers = [str(value).strip() for value in (values[0] if values else [])]
    if "consumo_id" not in headers:
        raise ValueError("No existe la columna consumo_id en la hoja de consumo interno.")
    id_index = headers.index("consumo_id")
    existing_rows = {
        str(row[id_index]).strip(): row_number
        for row_number, row in enumerate(values[1:], start=2)
        if len(row) > id_index and str(row[id_index]).strip()
    }
    updates = []
    additions = []
    last_column = column_number_to_letters(len(headers))
    for record in records:
        record_id = str(record.get("consumo_id", "")).strip()
        row_number = existing_rows.get(record_id)
        if row_number:
            row = list(values[row_number - 1]) + [""] * max(
                0,
                len(headers) - len(values[row_number - 1]),
            )
            for index, header in enumerate(headers):
                if header in columns:
                    value = record.get(header, "")
                    row[index] = "" if pd.isna(value) else value
            updates.append({
                "range": f"A{row_number}:{last_column}{row_number}",
                "values": [row],
            })
        else:
            additions.append([record.get(header, "") for header in headers])
    if updates:
        worksheet.batch_update(updates, value_input_option="RAW")
    if additions:
        worksheet.append_rows(additions, value_input_option="RAW")

def save_internal_consumption(kind, record):
    file_path, worksheet_name, columns = internal_consumption_config(kind)
    local_columns = columns + ["sincronizado_gsheets"]
    local = load_local_records(file_path, local_columns)
    record = {
        **record,
        "sincronizado_gsheets": "No",
    }
    local = pd.concat(
        [local, pd.DataFrame([record])],
        ignore_index=True,
    )
    local.to_csv(file_path, index=False, encoding="utf-8-sig")

    worksheet, error = get_named_gsheets_worksheet(
        INTERNAL_CONSUMPTION_SHEET_URL,
        worksheet_name,
        columns,
    )
    if error:
        return False, f"Consumo guardado localmente; no se pudo sincronizar: {error}"
    try:
        upsert_internal_consumption_records(worksheet, [record], columns)
    except Exception as sync_error:
        return False, f"Consumo guardado localmente; falló la sincronización: {sync_error}"

    local.loc[
        local["consumo_id"].astype(str) == str(record["consumo_id"]),
        "sincronizado_gsheets",
    ] = "Si"
    local.to_csv(file_path, index=False, encoding="utf-8-sig")
    read_internal_consumption_sheet_records.clear()
    return True, "Consumo registrado y sincronizado con Google Sheets."

def sync_pending_internal_consumption(kind):
    file_path, worksheet_name, columns = internal_consumption_config(kind)
    local_columns = columns + ["sincronizado_gsheets"]
    local = load_local_records(file_path, local_columns)
    pending = local[
        local["sincronizado_gsheets"].astype(str).str.strip().str.casefold() != "si"
    ]
    if pending.empty:
        return True, "No hay consumos pendientes de sincronización."

    worksheet, error = get_named_gsheets_worksheet(
        INTERNAL_CONSUMPTION_SHEET_URL,
        worksheet_name,
        columns,
    )
    if error:
        return False, error
    try:
        upsert_internal_consumption_records(
            worksheet,
            pending[columns].to_dict("records"),
            columns,
        )
    except Exception as sync_error:
        return False, f"No se pudieron sincronizar los consumos pendientes: {sync_error}"

    pending_ids = set(pending["consumo_id"].astype(str))
    local.loc[
        local["consumo_id"].astype(str).isin(pending_ids),
        "sincronizado_gsheets",
    ] = "Si"
    local.to_csv(file_path, index=False, encoding="utf-8-sig")
    read_internal_consumption_sheet_records.clear()
    return True, f"Se sincronizaron {len(pending_ids)} consumos con Google Sheets."

def combine_local_and_sheet_records(local_dataframe, sheet_records, key_column, columns):
    sheet_dataframe = pd.DataFrame(sheet_records)
    for dataframe in (local_dataframe, sheet_dataframe):
        for column in columns:
            if column not in dataframe.columns:
                dataframe[column] = ""
    combined = pd.concat(
        [sheet_dataframe[columns], local_dataframe[columns]],
        ignore_index=True,
    )
    combined = combined.drop_duplicates(subset=[key_column], keep="last")
    return combined[columns]

def load_production():
    columns = PRODUCTION_SHEET_COLUMNS
    local_raw = pd.read_csv(PRODUCTION_FILE) if PRODUCTION_FILE.exists() else pd.DataFrame()
    local = normalize_production_records(local_raw)
    if not local_raw.empty and (
        local_raw.columns.tolist() != columns
        or local_raw["fecha"].duplicated().any()
    ):
        local.to_csv(PRODUCTION_FILE, index=False, encoding="utf-8-sig")

    records, error = read_production_sheet_records()
    sheet = normalize_production_records(pd.DataFrame(records))
    dataframe = pd.concat([sheet, local], ignore_index=True)
    if not dataframe.empty:
        dataframe = dataframe.drop_duplicates(subset=["fecha"], keep="last")
        dataframe["fecha"] = pd.to_datetime(dataframe["fecha"], errors="coerce").dt.date
        for item in PRODUCTION_ITEMS:
            column = production_column_for_item(item)
            dataframe[column] = pd.to_numeric(dataframe[column], errors="coerce")
        dataframe = dataframe.sort_values("fecha", ascending=False).reset_index(drop=True)
    return dataframe[columns], error

def load_inventory():
    columns = INVENTORY_SHEET_COLUMNS
    local_raw = pd.read_csv(INVENTORY_FILE) if INVENTORY_FILE.exists() else pd.DataFrame()
    local = normalize_inventory_records(local_raw)
    if not local_raw.empty and (
        local_raw.columns.tolist() != columns
        or local_raw["fecha"].duplicated().any()
    ):
        local.to_csv(INVENTORY_FILE, index=False, encoding="utf-8-sig")

    records, error = read_inventory_sheet_records()
    sheet = normalize_inventory_records(pd.DataFrame(records))
    dataframe = pd.concat([sheet, local], ignore_index=True)
    if not dataframe.empty:
        dataframe = dataframe.drop_duplicates(subset=["fecha"], keep="last")
        dataframe["fecha"] = pd.to_datetime(dataframe["fecha"], errors="coerce").dt.date
        for column in INVENTORY_VALUE_COLUMNS:
            dataframe[column] = pd.to_numeric(dataframe[column], errors="coerce")
        dataframe = dataframe.sort_values("fecha", ascending=False).reset_index(drop=True)
    return dataframe[columns], error

def production_to_long(dataframe):
    columns = ["fecha", "producto_preparado", "cantidad", "unidad"]
    if dataframe.empty:
        return pd.DataFrame(columns=columns)
    rows = []
    for item in PRODUCTION_ITEMS:
        column = production_column_for_item(item)
        if column not in dataframe.columns:
            continue
        for _, row in dataframe.iterrows():
            rows.append({
                "fecha": row["fecha"],
                "producto_preparado": item["producto"],
                "cantidad": pd.to_numeric(row[column], errors="coerce"),
                "unidad": item["unidad"],
            })
    return pd.DataFrame(rows, columns=columns)

def load_attendance():
    columns = ATTENDANCE_SHEET_COLUMNS
    local = load_local_records(ATTENDANCE_FILE, columns)
    records, error = read_attendance_sheet_records()
    dataframe = combine_local_and_sheet_records(
        local,
        records,
        "registro_id",
        columns,
    )
    return normalize_attendance_records(dataframe), error

def normalize_customer_phone(value):
    if value is None or pd.isna(value):
        return ""
    return re.sub(r"[^0-9]", "", str(value))

def upsert_customer_visits_to_worksheet(worksheet, records):
    values = worksheet.get_all_values()
    headers = [str(value).strip() for value in (values[0] if values else [])]
    if "visita_id" not in headers:
        raise ValueError("No existe la columna visita_id en la hoja de fidelización.")
    id_index = headers.index("visita_id")
    existing_rows = {
        str(row[id_index]).strip(): row_number
        for row_number, row in enumerate(values[1:], start=2)
        if len(row) > id_index and str(row[id_index]).strip()
    }
    updates = []
    additions = []
    last_column = column_number_to_letters(len(headers))
    for record in records:
        row_number = existing_rows.get(str(record.get("visita_id", "")).strip())
        if row_number:
            row = list(values[row_number - 1]) + [""] * max(
                0,
                len(headers) - len(values[row_number - 1]),
            )
            for index, header in enumerate(headers):
                if header in FIDELITY_SHEET_COLUMNS:
                    row[index] = record.get(header, "")
            updates.append({
                "range": f"A{row_number}:{last_column}{row_number}",
                "values": [row],
            })
        else:
            additions.append([record.get(header, "") for header in headers])
    if updates:
        worksheet.batch_update(updates, value_input_option="RAW")
    if additions:
        worksheet.append_rows(additions, value_input_option="RAW")

def load_fidelity_visits():
    local_columns = FIDELITY_SHEET_COLUMNS + ["sincronizado_gsheets"]
    local = load_local_records(FIDELITY_FILE, local_columns)
    sheet_records, error = read_fidelity_sheet_records()
    sheet = pd.DataFrame(sheet_records)
    for column in local_columns:
        if column not in sheet.columns:
            sheet[column] = ""
    sheet["sincronizado_gsheets"] = "Si"
    combined = pd.concat(
        [sheet[local_columns], local],
        ignore_index=True,
    )
    combined = combined.drop_duplicates(subset=["visita_id"], keep="last")
    combined["telefono"] = combined["telefono"].map(normalize_customer_phone)
    combined["nombre"] = combined["nombre"].astype("string").fillna("").str.strip()
    combined["fecha"] = pd.to_datetime(combined["fecha"], errors="coerce").dt.date
    combined = combined[
        combined["visita_id"].astype(str).str.strip().ne("")
        & combined["telefono"].str.len().between(10, 15)
        & combined["fecha"].notna()
    ].copy()
    return combined[FIDELITY_SHEET_COLUMNS + ["sincronizado_gsheets"]], error

def save_customer_visit(phone, name, employee):
    phone = normalize_customer_phone(phone)
    timestamp = now_cdmx()
    record = {
        "visita_id": str(uuid.uuid4()),
        "telefono": phone,
        "nombre": str(name).strip(),
        "fecha": timestamp.date().isoformat(),
        "fecha_hora": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
        "registrado_por": str(employee).strip(),
        "sincronizado_gsheets": "No",
    }
    columns = FIDELITY_SHEET_COLUMNS + ["sincronizado_gsheets"]
    local = load_local_records(FIDELITY_FILE, columns)
    local = pd.concat([local, pd.DataFrame([record])], ignore_index=True)
    local.to_csv(FIDELITY_FILE, index=False, encoding="utf-8-sig")

    worksheet, error = get_fidelity_worksheet()
    if error:
        return False, f"Visita guardada localmente; no se pudo sincronizar con Google Sheets: {error}"
    try:
        upsert_customer_visits_to_worksheet(worksheet, [record])
    except Exception as sync_error:
        return False, f"Visita guardada localmente; no se pudo sincronizar con Google Sheets: {sync_error}"

    local.loc[local["visita_id"].astype(str) == record["visita_id"], "sincronizado_gsheets"] = "Si"
    local.to_csv(FIDELITY_FILE, index=False, encoding="utf-8-sig")
    read_fidelity_sheet_records.clear()
    return True, "Visita registrada y sincronizada con Google Sheets."

def sync_pending_fidelity_visits():
    columns = FIDELITY_SHEET_COLUMNS + ["sincronizado_gsheets"]
    local = load_local_records(FIDELITY_FILE, columns)
    pending = local[local["sincronizado_gsheets"].astype(str).str.strip().str.casefold() != "si"]
    if pending.empty:
        return True, "No hay visitas pendientes de sincronización."

    worksheet, error = get_fidelity_worksheet()
    if error:
        return False, error
    try:
        records = pending[FIDELITY_SHEET_COLUMNS].to_dict("records")
        upsert_customer_visits_to_worksheet(worksheet, records)
    except Exception as sync_error:
        return False, f"No se pudieron sincronizar las visitas pendientes: {sync_error}"

    pending_ids = set(pending["visita_id"].astype(str))
    local.loc[local["visita_id"].astype(str).isin(pending_ids), "sincronizado_gsheets"] = "Si"
    local.to_csv(FIDELITY_FILE, index=False, encoding="utf-8-sig")
    read_fidelity_sheet_records.clear()
    return True, f"Se sincronizaron {len(pending_ids)} visitas con Google Sheets."

def normalize_attendance_records(dataframe):
    columns = ATTENDANCE_SHEET_COLUMNS
    if dataframe.empty:
        return pd.DataFrame(columns=columns)

    source = dataframe.copy()
    for column in columns:
        if column not in source.columns:
            source[column] = ""
    source["fecha"] = pd.to_datetime(source["fecha"], errors="coerce").dt.date
    source["colaborador"] = source["colaborador"].astype("string").fillna("").str.strip()
    source = source[
        source["fecha"].notna()
        & source["colaborador"].ne("")
    ].copy()
    source["_colaborador_key"] = source["colaborador"].str.casefold()

    rows = []
    for (attendance_date, collaborator_key), day_records in source.groupby(
        ["fecha", "_colaborador_key"],
        sort=False,
    ):
        collaborator = str(day_records.iloc[-1]["colaborador"]).strip()
        record = {
            "registro_id": f"{attendance_date.isoformat()}|{collaborator}",
            "fecha": attendance_date,
            "colaborador": collaborator,
        }
        for column in [
            "hora_entrada",
            "hora_salida",
            "registrado_por",
            "fecha_hora_registro",
        ]:
            values = day_records[column].dropna()
            values = values[values.astype(str).str.strip() != ""]
            record[column] = values.iloc[-1] if not values.empty else ""
        record["horas_trabajadas"] = calculate_attendance_hours(
            record["hora_entrada"],
            record["hora_salida"],
        )
        rows.append(record)
    return pd.DataFrame(rows, columns=columns)

def column_number_to_letters(column_number):
    letters = ""
    while column_number:
        column_number, remainder = divmod(column_number - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters

def upsert_records_to_worksheet(worksheet, records, key_column):
    values = worksheet.get_all_values()
    headers = [str(value).strip() for value in (values[0] if values else [])]
    if key_column not in headers:
        raise ValueError(f"No existe la columna {key_column} en la hoja.")
    key_index = headers.index(key_column)
    last_column = column_number_to_letters(len(headers))
    existing_rows = {
        str(row[key_index]).strip(): row_number
        for row_number, row in enumerate(values[1:], start=2)
        if len(row) > key_index and str(row[key_index]).strip()
    }
    updates = []
    additions = []
    for record in records:
        row = [record.get(header, "") for header in headers]
        existing_row = existing_rows.get(str(record.get(key_column, "")).strip())
        if existing_row:
            updates.append({
                "range": f"A{existing_row}:{last_column}{existing_row}",
                "values": [row],
            })
        else:
            additions.append(row)
    if updates:
        worksheet.batch_update(updates, value_input_option="RAW")
    if additions:
        worksheet.append_rows(additions, value_input_option="RAW")

def parse_attendance_sheet_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    value = str(value).strip()
    for date_format in (
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y",
        "%m/%d/%Y",
    ):
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            continue
    return None

def upsert_attendance_record_to_worksheet(worksheet, record):
    values = worksheet.get_all_values()
    headers = [str(value).strip() for value in (values[0] if values else [])]
    required_headers = ["registro_id", "fecha", "colaborador"]
    missing_headers = [header for header in required_headers if header not in headers]
    if missing_headers:
        raise ValueError(f"Faltan columnas en la hoja del checador: {', '.join(missing_headers)}")

    date_index = headers.index("fecha")
    collaborator_index = headers.index("colaborador")
    id_index = headers.index("registro_id")
    collaborator_key = str(record["colaborador"]).strip().casefold()
    matching_rows = []
    for row_number, row in enumerate(values[1:], start=2):
        row_date = row[date_index] if len(row) > date_index else ""
        row_collaborator = row[collaborator_index] if len(row) > collaborator_index else ""
        row_id = row[id_index] if len(row) > id_index else ""
        matches_composite_key = (
            parse_attendance_sheet_date(row_date) == date.fromisoformat(record["fecha"])
            and str(row_collaborator).strip().casefold() == collaborator_key
        )
        if matches_composite_key or str(row_id).strip() == record["registro_id"]:
            matching_rows.append((row_number, row))

    if not matching_rows:
        worksheet.append_row(
            [record.get(header, "") for header in headers],
            value_input_option="RAW",
        )
        return

    for _, existing_row in matching_rows:
        for column in ["hora_entrada", "hora_salida", "registrado_por"]:
            current_value = record.get(column, "")
            column_index = headers.index(column) if column in headers else None
            existing_value = (
                existing_row[column_index]
                if column_index is not None and len(existing_row) > column_index
                else ""
            )
            if (pd.isna(current_value) or not str(current_value).strip()) and str(existing_value).strip():
                record[column] = existing_value
    record["horas_trabajadas"] = calculate_attendance_hours(
        record.get("hora_entrada", ""),
        record.get("hora_salida", ""),
    )

    target_row_number, target_values = matching_rows[0]
    updated_row = list(target_values) + [""] * max(0, len(headers) - len(target_values))
    for column_index, header in enumerate(headers):
        if header in record:
            updated_row[column_index] = record[header]
    last_column = column_number_to_letters(len(headers))
    worksheet.batch_update(
        [{
            "range": f"A{target_row_number}:{last_column}{target_row_number}",
            "values": [updated_row],
        }],
        value_input_option="RAW",
    )
    for duplicate_row_number, _ in reversed(matching_rows[1:]):
        worksheet.delete_rows(duplicate_row_number)

def save_production_day(fecha_produccion, quantities, registrado_por):
    dataframe, _ = load_production()
    day_key = fecha_produccion.isoformat()
    dataframe = dataframe[dataframe["fecha"] != fecha_produccion].copy()
    timestamp = now_cdmx().strftime("%Y-%m-%d %H:%M:%S")
    record = {
        "fecha": day_key,
        "registrado_por": registrado_por,
        "fecha_hora_registro": timestamp,
    }
    for item in PRODUCTION_ITEMS:
        product = item["producto"]
        record[production_column_for_item(item)] = float(quantities.get(product, 0))
    dataframe = pd.concat([dataframe, pd.DataFrame([record])], ignore_index=True)
    dataframe.to_csv(PRODUCTION_FILE, index=False, encoding="utf-8-sig")
    worksheet, error = get_production_worksheet()
    if error:
        return False, f"Producción guardada localmente, pero no se sincronizó: {error}"
    try:
        upsert_records_to_worksheet(worksheet, [record], "fecha")
        read_production_sheet_records.clear()
        return True, "Producción guardada y sincronizada con Google Sheets."
    except Exception as error:
        return False, f"Producción guardada localmente, pero falló la sincronización: {error}"

def save_production_history(original, edited):
    date_column = "fecha"
    original_dates = pd.to_datetime(original[date_column], errors="coerce").dt.date
    edited_dates = pd.to_datetime(edited[date_column], errors="coerce").dt.date
    if edited_dates.isna().any():
        return False, "Cada registro debe conservar una fecha válida."
    if edited_dates.duplicated().any():
        return False, "Solo puede haber un registro de producción por fecha."
    if set(original_dates) != set(edited_dates):
        return False, "No cambies las fechas desde el historial de producción."

    original_by_date = {
        row[date_column]: row
        for _, row in original.assign(**{date_column: original_dates}).iterrows()
    }
    changed_records = []
    for index, (_, row) in enumerate(edited.iterrows()):
        production_date = edited_dates.iloc[index]
        previous = original_by_date[production_date]
        record = row.to_dict()
        record[date_column] = production_date.isoformat()
        changed = False
        for item in PRODUCTION_ITEMS:
            column = production_column_for_item(item)
            old_value = pd.to_numeric(pd.Series([previous[column]]), errors="coerce").iloc[0]
            new_value = pd.to_numeric(pd.Series([row[column]]), errors="coerce").iloc[0]
            if pd.isna(old_value) and pd.isna(new_value):
                record[column] = ""
                continue
            if pd.isna(new_value):
                record[column] = ""
                changed = True
                continue
            if new_value < 0:
                return False, f"La cantidad de {item['producto']} no puede ser negativa."
            record[column] = float(new_value)
            if pd.isna(old_value) or old_value != new_value:
                changed = True
        if changed:
            changed_records.append(record)

    if not changed_records:
        return True, "No hay cambios de producción que guardar."

    worksheet, error = get_production_worksheet()
    if error:
        return False, f"No se actualizaron los cambios: {error}"
    try:
        upsert_records_to_worksheet(worksheet, changed_records, date_column)
    except Exception as error:
        return False, f"No se pudieron actualizar los cambios en Google Sheets: {error}"

    read_production_sheet_records.clear()
    try:
        normalized = normalize_production_records(edited)
        normalized.to_csv(PRODUCTION_FILE, index=False, encoding="utf-8-sig")
    except Exception as error:
        return False, f"Google Sheets se actualizó, pero falló el respaldo local: {error}"
    return True, "Cambios de producción guardados en Google Sheets."

def delete_production_day(fecha_produccion):
    production_date = pd.to_datetime(fecha_produccion, errors="coerce")
    if pd.isna(production_date):
        return False, "La fecha de producción no es válida."
    production_date = production_date.date()

    worksheet, error = get_production_worksheet()
    if error:
        return False, f"No se eliminó el registro: {error}"
    try:
        headers = [str(value).strip() for value in worksheet.row_values(1)]
        if "fecha" not in headers:
            return False, "La hoja no tiene la columna fecha; no se eliminó ningún registro."
        matching_rows = []
        for row_number, value in enumerate(
            worksheet.col_values(headers.index("fecha") + 1)[1:],
            start=2,
        ):
            row_date = pd.to_datetime(value, errors="coerce")
            if not pd.isna(row_date) and row_date.date() == production_date:
                matching_rows.append(row_number)
        if len(matching_rows) > 1:
            return False, f"Hay varias filas para {production_date.isoformat()} en Google Sheets; no se eliminó ninguna."
        if matching_rows:
            worksheet.delete_rows(matching_rows[0])
    except Exception as error:
        return False, f"No se pudo eliminar el registro de Google Sheets: {error}"

    try:
        local_raw = pd.read_csv(PRODUCTION_FILE) if PRODUCTION_FILE.exists() else pd.DataFrame()
        local = normalize_production_records(local_raw)
        local_dates = pd.to_datetime(local["fecha"], errors="coerce").dt.date
        local = local[local_dates != production_date]
        local.to_csv(PRODUCTION_FILE, index=False, encoding="utf-8-sig")
    except Exception as error:
        read_production_sheet_records.clear()
        return False, f"El registro se eliminó de Google Sheets, pero falló el respaldo local: {error}"
    read_production_sheet_records.clear()
    return True, f"Registro de producción del {production_date.isoformat()} eliminado de Google Sheets."

def save_inventory_snapshot(fecha_inventario, momento, quantities, registrado_por):
    if momento not in INVENTORY_STAGES:
        return False, "Selecciona un momento válido para el inventario."
    inventory_date = fecha_inventario.isoformat()
    dataframe, _ = load_inventory()
    current_day = dataframe[dataframe["fecha"] == fecha_inventario]
    record = {column: "" for column in INVENTORY_SHEET_COLUMNS}
    if not current_day.empty:
        for column, value in current_day.iloc[-1].to_dict().items():
            record[column] = "" if pd.isna(value) else value
    record["fecha"] = inventory_date
    for item in PRODUCTION_ITEMS:
        product = item["producto"]
        quantity = float(quantities.get(product, 0))
        if quantity < 0:
            return False, f"La cantidad de {product} no puede ser negativa."
        record[inventory_column_for_item(item, momento)] = quantity
    record["registrado_por"] = registrado_por
    record["fecha_hora_registro"] = now_cdmx().strftime("%Y-%m-%d %H:%M:%S")

    dataframe = dataframe[dataframe["fecha"] != fecha_inventario].copy()
    dataframe = pd.concat([dataframe, pd.DataFrame([record])], ignore_index=True)
    normalized = normalize_inventory_records(dataframe)
    normalized.to_csv(INVENTORY_FILE, index=False, encoding="utf-8-sig")
    worksheet, error = get_inventory_worksheet()
    if error:
        return False, f"Inventario guardado localmente, pero no se sincronizó: {error}"
    try:
        upsert_records_to_worksheet(worksheet, [record], "fecha")
        read_inventory_sheet_records.clear()
        return True, "Inventario guardado y sincronizado con Google Sheets."
    except Exception as error:
        return False, f"Inventario guardado localmente, pero falló la sincronización: {error}"

def save_inventory_history(original, edited):
    original_dates = pd.to_datetime(original["fecha"], errors="coerce").dt.date
    edited_dates = pd.to_datetime(edited["fecha"], errors="coerce").dt.date
    if edited_dates.isna().any():
        return False, "Cada registro de inventario debe conservar una fecha válida."
    if edited_dates.duplicated().any():
        return False, "Solo puede haber un registro de inventario por fecha."
    if set(original_dates) != set(edited_dates):
        return False, "No cambies las fechas desde el historial de inventario."

    original_by_date = {
        row["fecha"]: row
        for _, row in original.assign(fecha=original_dates).iterrows()
    }
    changed_records = []
    for index, (_, row) in enumerate(edited.iterrows()):
        inventory_date = edited_dates.iloc[index]
        previous = original_by_date[inventory_date]
        record = row.to_dict()
        record["fecha"] = inventory_date.isoformat()
        changed = False
        for column in INVENTORY_VALUE_COLUMNS:
            old_value = pd.to_numeric(pd.Series([previous[column]]), errors="coerce").iloc[0]
            new_value = pd.to_numeric(pd.Series([row[column]]), errors="coerce").iloc[0]
            if pd.isna(old_value) and pd.isna(new_value):
                record[column] = ""
                continue
            if pd.isna(new_value):
                record[column] = ""
                changed = True
                continue
            if new_value < 0:
                return False, f"La cantidad en {column} no puede ser negativa."
            record[column] = float(new_value)
            if pd.isna(old_value) or old_value != new_value:
                changed = True
        if changed:
            changed_records.append(record)

    if not changed_records:
        return True, "No hay cambios de inventario que guardar."

    worksheet, error = get_inventory_worksheet()
    if error:
        return False, f"No se actualizaron los cambios: {error}"
    try:
        upsert_records_to_worksheet(worksheet, changed_records, "fecha")
    except Exception as error:
        return False, f"No se pudieron actualizar los cambios en Google Sheets: {error}"

    read_inventory_sheet_records.clear()
    try:
        normalized = normalize_inventory_records(edited)
        normalized.to_csv(INVENTORY_FILE, index=False, encoding="utf-8-sig")
    except Exception as error:
        return False, f"Google Sheets se actualizó, pero falló el respaldo local: {error}"
    return True, "Cambios de inventario guardados en Google Sheets."

def delete_inventory_day(fecha_inventario):
    inventory_date = pd.to_datetime(fecha_inventario, errors="coerce")
    if pd.isna(inventory_date):
        return False, "La fecha de inventario no es válida."
    inventory_date = inventory_date.date()

    worksheet, error = get_inventory_worksheet()
    if error:
        return False, f"No se eliminó el registro: {error}"
    try:
        headers = [str(value).strip() for value in worksheet.row_values(1)]
        if "fecha" not in headers:
            return False, "La hoja no tiene la columna fecha; no se eliminó ningún registro."
        matching_rows = []
        for row_number, value in enumerate(
            worksheet.col_values(headers.index("fecha") + 1)[1:],
            start=2,
        ):
            row_date = pd.to_datetime(value, errors="coerce")
            if not pd.isna(row_date) and row_date.date() == inventory_date:
                matching_rows.append(row_number)
        if len(matching_rows) > 1:
            return False, f"Hay varias filas para {inventory_date.isoformat()} en Google Sheets; no se eliminó ninguna."
        if matching_rows:
            worksheet.delete_rows(matching_rows[0])
    except Exception as error:
        return False, f"No se pudo eliminar el registro de Google Sheets: {error}"

    try:
        local_raw = pd.read_csv(INVENTORY_FILE) if INVENTORY_FILE.exists() else pd.DataFrame()
        local = normalize_inventory_records(local_raw)
        local_dates = pd.to_datetime(local["fecha"], errors="coerce").dt.date
        local = local[local_dates != inventory_date]
        local.to_csv(INVENTORY_FILE, index=False, encoding="utf-8-sig")
    except Exception as error:
        read_inventory_sheet_records.clear()
        return False, f"El registro se eliminó de Google Sheets, pero falló el respaldo local: {error}"
    read_inventory_sheet_records.clear()
    return True, f"Registro de inventario del {inventory_date.isoformat()} eliminado de Google Sheets."

def parse_time_value(value, default_value):
    if isinstance(value, time):
        return value
    try:
        return datetime.strptime(str(value).strip()[:5], "%H:%M").time()
    except (TypeError, ValueError):
        return default_value

def calculate_attendance_hours(hora_entrada, hora_salida):
    entry = parse_time_value(hora_entrada, None)
    exit_time = parse_time_value(hora_salida, None)
    if entry is None or exit_time is None:
        return ""
    work_date = today_cdmx()
    start = datetime.combine(work_date, entry)
    end = datetime.combine(work_date, exit_time)
    hours = (end - start).total_seconds() / 3600
    if hours < 0:
        hours += 24
    return round(hours, 2)

def save_attendance_record(fecha_value, colaborador, tipo_marcacion, hora_marcacion):
    dataframe, _ = load_attendance()
    record_id = f"{fecha_value.isoformat()}|{colaborador}"
    existing = dataframe[
        (dataframe["fecha"] == fecha_value)
        & (dataframe["colaborador"].astype(str).str.strip().str.casefold() == colaborador.strip().casefold())
    ] if not dataframe.empty else pd.DataFrame()
    previous_record = existing.iloc[-1].to_dict() if not existing.empty else {}
    previous_record = {
        key: "" if pd.isna(value) else value
        for key, value in previous_record.items()
    }
    timestamp = now_cdmx().strftime("%Y-%m-%d %H:%M:%S")
    record = {
        "registro_id": record_id,
        "fecha": fecha_value.isoformat(),
        "colaborador": colaborador,
        "hora_entrada": previous_record.get("hora_entrada", ""),
        "hora_salida": previous_record.get("hora_salida", ""),
        "horas_trabajadas": "",
        "registrado_por": previous_record.get("registrado_por", ""),
        "fecha_hora_registro": timestamp,
    }
    record["hora_entrada" if tipo_marcacion == "entrada" else "hora_salida"] = (
        hora_marcacion.strftime("%H:%M")
    )
    record["horas_trabajadas"] = calculate_attendance_hours(
        record["hora_entrada"],
        record["hora_salida"],
    )
    dataframe = load_local_records(ATTENDANCE_FILE, ATTENDANCE_SHEET_COLUMNS)
    local_dates = pd.to_datetime(dataframe["fecha"], errors="coerce").dt.date
    local_collaborators = (
        dataframe["colaborador"]
        .astype("string")
        .fillna("")
        .str.strip()
        .str.casefold()
    )
    duplicate_local_rows = (
        (local_dates == fecha_value)
        & (local_collaborators == colaborador.strip().casefold())
    )
    dataframe = dataframe[~duplicate_local_rows].copy()
    dataframe = pd.concat([dataframe, pd.DataFrame([record])], ignore_index=True)
    dataframe.to_csv(ATTENDANCE_FILE, index=False, encoding="utf-8-sig")
    worksheet, error = get_attendance_worksheet()
    if error:
        return False, f"Checador guardado localmente, pero no se sincronizó: {error}"
    try:
        upsert_attendance_record_to_worksheet(worksheet, record)
        read_attendance_sheet_records.clear()
        label = "entrada" if tipo_marcacion == "entrada" else "salida"
        return True, f"Hora de {label} guardada y sincronizada con Google Sheets."
    except Exception as error:
        return False, f"Checador guardado localmente, pero falló la sincronización: {error}"

def load_kyte_recipes():
    columns = ["producto_final", "insumo_preparado", "cantidad_por_unidad", "unidad_consumo"]
    sheet_records, _ = read_kyte_recipe_sheet_records()
    if sheet_records:
        dataframe = pd.DataFrame(sheet_records)
    elif KYTE_RECIPE_FILE.exists():
        dataframe = pd.read_csv(KYTE_RECIPE_FILE)
    else:
        dataframe = pd.DataFrame(DEFAULT_KYTE_RECIPES, columns=columns)
    for column in columns:
        if column not in dataframe.columns:
            dataframe[column] = ""
    dataframe = dataframe[columns]
    dataframe["producto_final"] = dataframe["producto_final"].fillna("").astype(str).str.strip()
    dataframe["insumo_preparado"] = dataframe["insumo_preparado"].fillna("").astype(str).str.strip()
    dataframe["unidad_consumo"] = dataframe["unidad_consumo"].fillna("").astype(str).str.strip()

    cheese_products = {
        "flauta de queso": "Queso Durangueño",
        "chilaquiles suizos": "Queso manchego",
        "torta de chilaquiles": "Queso manchego",
        "enchiladas suizas": "Queso manchego",
        "quesabirrias": "Queso manchego",
        "enfrijoladas": "Queso manchego",
    }
    new_recipe_products = {"birria", "enchiladas suizas", "quesabirrias", "enfrijoladas"}
    for index, row in dataframe.iterrows():
        product_key = normalize_kyte_text(row["producto_final"])
        ingredient_key = normalize_kyte_text(row["insumo_preparado"])
        if ingredient_key == "queso" and product_key in cheese_products:
            dataframe.at[index, "insumo_preparado"] = cheese_products[product_key]
        elif product_key in new_recipe_products and ingredient_key == "pollo":
            dataframe.at[index, "insumo_preparado"] = "Pollo preparado"

    supplemental_recipes = [
        recipe for recipe in DEFAULT_KYTE_RECIPES
        if normalize_kyte_text(recipe["producto_final"]) in new_recipe_products
    ]
    for recipe in supplemental_recipes:
        product_key = normalize_kyte_text(recipe["producto_final"])
        ingredient_key = normalize_kyte_text(recipe["insumo_preparado"])
        matching = dataframe.index[
            dataframe["producto_final"].apply(normalize_kyte_text).eq(product_key)
            & dataframe["insumo_preparado"].apply(normalize_kyte_text).eq(ingredient_key)
        ].tolist()
        if matching:
            if len(matching) > 1:
                dataframe = dataframe.drop(index=matching[1:])
        else:
            dataframe = pd.concat(
                [dataframe, pd.DataFrame([recipe], columns=columns)],
                ignore_index=True,
            )
    dataframe["cantidad_por_unidad"] = pd.to_numeric(
        dataframe["cantidad_por_unidad"],
        errors="coerce",
    ).fillna(0)
    return dataframe

def save_kyte_recipes(dataframe):
    columns = ["producto_final", "insumo_preparado", "cantidad_por_unidad", "unidad_consumo"]
    cleaned = dataframe[columns].copy()
    cleaned["producto_final"] = cleaned["producto_final"].fillna("").astype(str).str.strip()
    cleaned["insumo_preparado"] = cleaned["insumo_preparado"].fillna("").astype(str).str.strip()
    cleaned["cantidad_por_unidad"] = pd.to_numeric(
        cleaned["cantidad_por_unidad"],
        errors="coerce",
    ).fillna(0)
    cleaned["unidad_consumo"] = cleaned["unidad_consumo"].fillna("").astype(str).str.strip()
    cleaned = cleaned[
        (cleaned["producto_final"] != "")
        & (cleaned["insumo_preparado"] != "")
        & (cleaned["cantidad_por_unidad"] > 0)
        & (cleaned["unidad_consumo"] != "")
    ]
    cleaned.to_csv(KYTE_RECIPE_FILE, index=False, encoding="utf-8-sig")
    worksheet, error = get_kyte_recipes_worksheet()
    if error:
        return False, f"Catálogo guardado localmente, pero no se sincronizó: {error}"
    try:
        worksheet.clear()
        rows = [KYTE_RECIPE_SHEET_COLUMNS]
        rows.extend(cleaned[KYTE_RECIPE_SHEET_COLUMNS].values.tolist())
        worksheet.update(rows, "A1", value_input_option="RAW")
        read_kyte_recipe_sheet_records.clear()
        return True, "Catálogo de gramajes guardado y sincronizado con Google Sheets."
    except Exception as error:
        return False, f"Catálogo guardado localmente, pero falló la sincronización: {error}"

def get_period_dates(filter_option):
    today = today_cdmx()
    if filter_option == "Hoy":
        return today, today
    if filter_option == "Esta semana":
        return today - timedelta(days=today.weekday()), today
    if filter_option == "Este mes":
        return today.replace(day=1), today
    return today, today

def filter_orders_by_date(df, start_date, end_date):
    if df.empty:
        return df
    return df[(df["fecha"] >= start_date) & (df["fecha"] <= end_date)].copy()

def make_order_level_table(df):
    if df.empty:
        return pd.DataFrame()

    rows = []
    for pedido_id, g in df.groupby("pedido_id"):
        g_sorted = g.sort_values("fecha_hora")
        first = g_sorted.iloc[0]

        no_combos = int(g["no_combos"].sum())
        no_flautas = int(sum(g[col].sum() for col in FLAUTA_COLS.values()))
        no_tortas = int(g["no_tortas"].sum())
        no_chilaquiles = int(g["no_chilaquiles"].sum())
        no_aguas = int(sum(g[col].sum() for col in AGUA_COLS.values()))
        no_refrescos = int(sum(g[col].sum() for col in REFRESCO_COLS.values()))
        no_bolis = int(sum(g[col].sum() for col in BOLI_COLS.values()))

        rows.append({
            "pedido_id": int(pedido_id),
            "hora": first["fecha_hora"].strftime("%H:%M:%S") if pd.notna(first["fecha_hora"]) else "",
            "estado": first["estado"],
            "monto": float(g["total_pedido"].max()),
            "no_items": int(g["cantidad"].sum()),
            "tipo_pago": first["metodo_pago"],
            "empleado": first["empleado"],
            "cancelado_por": first.get("cancelado_por", "") if str(first.get("cancelado", "No")) == "Si" else "",
            "hora_cancelacion": first.get("fecha_cancelacion", "") if str(first.get("cancelado", "No")) == "Si" else "",
            "no_combos": no_combos,
            "no_flautas": no_flautas,
            "no_tortas": no_tortas,
            "no_chilaquiles": no_chilaquiles,
            "no_aguas": no_aguas,
            "no_refrescos": no_refrescos,
            "no_bolis": no_bolis,
        })

    return pd.DataFrame(rows).sort_values("pedido_id", ascending=False)

def make_daily_summary(df):
    if df.empty:
        return pd.DataFrame()

    rows = []
    for fecha, g in df.groupby("fecha"):
        row = {
            "fecha": fecha.strftime("%Y-%m-%d") if hasattr(fecha, "strftime") else str(fecha),
            "no_combos": int(g["no_combos"].sum()),
            "no_tortas": int(g["no_tortas"].sum()),
            "no_chilaquiles": int(g["no_chilaquiles"].sum()),
            "no_cafes": int(g["no_cafes"].sum()),
        }
        for sabor, col in FLAUTA_COLS.items():
            row[f"flautas_{slug(sabor)}"] = int(g[col].sum())
        for sabor, col in AGUA_COLS.items():
            row[f"aguas_{slug(sabor)}"] = int(g[col].sum())
        for sabor, col in REFRESCO_COLS.items():
            row[f"refrescos_{slug(sabor)}"] = int(g[col].sum())
        for sabor, col in BOLI_COLS.items():
            row[f"bolis_{slug(sabor)}"] = int(g[col].sum())
        rows.append(row)

    return pd.DataFrame(rows).sort_values("fecha")


def cash_cut_exists(fecha_corte, turno=FIRST_SHIFT):
    cortes = load_cash_cuts()
    if cortes.empty:
        return False
    same_date = cortes["fecha_corte"].astype(str) == fecha_corte.strftime("%Y-%m-%d")
    same_shift = cortes["turno"].apply(normalize_shift) == normalize_shift(turno)
    return (same_date & same_shift).any()

def load_requisitions():
    cols = ["fecha_hora", "fecha_requisicion", "fecha_para_compra", "empleado", "descripcion", "gramaje", "medida", "nota"]
    if not REQUISITIONS_FILE.exists():
        return pd.DataFrame(columns=cols)
    df = pd.read_csv(REQUISITIONS_FILE)
    for col in cols:
        if col not in df.columns:
            df[col] = ""
    df["fecha_requisicion"] = pd.to_datetime(df["fecha_requisicion"], errors="coerce").dt.date
    df["fecha_para_compra"] = pd.to_datetime(df["fecha_para_compra"], errors="coerce").dt.date
    df["medida"] = pd.to_numeric(df["medida"], errors="coerce").fillna(0)
    return df

def save_requisition_rows(rows):
    df_old = load_requisitions()
    df_new = pd.DataFrame(rows)
    df = pd.concat([df_old, df_new], ignore_index=True)
    df.to_csv(REQUISITIONS_FILE, index=False, encoding="utf-8-sig")

# =========================
# COMPRAS DE PROVEEDORES & GOOGLE SHEETS
# =========================

DEFAULT_PROVEEDORES_COMPRAS = [
    "Sueldos",
    "Torres",
    "3B",
    "Java",
    "Pollería",
    "Carnicería",
    "HR Foods",
    "Coca Cola",
    "Panadería",
    "Materias primas",
    "Tortillería",
    "Agua",
]

OTRO_PROVEEDOR = "Otro"

UNIDADES_MEDIDA_COMPRAS = [
    "kg",
    "pieza",
    "litro",
    "gramo",
    "mililitro",
    "paquete",
    "caja",
    "bolsa",
    "bulto",
    "rollo",
    "garrafon",
    "charola",
    "pago",
    "otro",
]

DEFAULT_PURCHASE_CATALOG = [
    {"producto": "Sueldos", "unidad_default": "pago", "proveedor_sugerido": "Sueldos", "activo": True},
    {"producto": "Pechuga de pollo", "unidad_default": "kg", "proveedor_sugerido": "Pollería", "activo": True},
    {"producto": "Papa", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Chorizo", "unidad_default": "kg", "proveedor_sugerido": "Carnicería", "activo": True},
    {"producto": "Carne de puerco", "unidad_default": "kg", "proveedor_sugerido": "Carnicería", "activo": True},
    {"producto": "Longaniza", "unidad_default": "kg", "proveedor_sugerido": "Carnicería", "activo": True},
    {"producto": "Queso Oaxaca", "unidad_default": "kg", "proveedor_sugerido": "HR Foods", "activo": True},
    {"producto": "Queso manchego", "unidad_default": "kg", "proveedor_sugerido": "HR Foods", "activo": True},
    {"producto": "Crema", "unidad_default": "litro", "proveedor_sugerido": "HR Foods", "activo": True},
    {"producto": "Lechuga", "unidad_default": "pieza", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Cebolla", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Jitomate", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Tomate verde", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Chile", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Tortilla para flauta", "unidad_default": "kg", "proveedor_sugerido": "Otro", "activo": True},
    {"producto": "Bolillo", "unidad_default": "pieza", "proveedor_sugerido": "Otro", "activo": True},
    {"producto": "Manteca", "unidad_default": "kg", "proveedor_sugerido": "HR Foods", "activo": True},
    {"producto": "Aceite", "unidad_default": "litro", "proveedor_sugerido": "3B", "activo": True},
    {"producto": "Mango", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Fresa", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Pepino", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Limon", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Jamaica", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Tamarindo", "unidad_default": "kg", "proveedor_sugerido": "Torres", "activo": True},
    {"producto": "Horchata / concentrado", "unidad_default": "litro", "proveedor_sugerido": "Java", "activo": True},
    {"producto": "Azucar", "unidad_default": "kg", "proveedor_sugerido": "3B", "activo": True},
    {"producto": "Hielo", "unidad_default": "bolsa", "proveedor_sugerido": "Otro", "activo": True},
    {"producto": "Coca Cola", "unidad_default": "pieza", "proveedor_sugerido": "3B", "activo": True},
    {"producto": "Fanta", "unidad_default": "pieza", "proveedor_sugerido": "3B", "activo": True},
    {"producto": "Sprite", "unidad_default": "pieza", "proveedor_sugerido": "3B", "activo": True},
    {"producto": "Naranjada", "unidad_default": "pieza", "proveedor_sugerido": "3B", "activo": True},
    {"producto": "Del Valle mango", "unidad_default": "pieza", "proveedor_sugerido": "3B", "activo": True},
    {"producto": "Del Valle durazno", "unidad_default": "pieza", "proveedor_sugerido": "3B", "activo": True},
    {"producto": "Agua Ciel", "unidad_default": "pieza", "proveedor_sugerido": "3B", "activo": True},
    {"producto": "Cafe", "unidad_default": "kg", "proveedor_sugerido": "Java", "activo": True},
    {"producto": "Servilletas", "unidad_default": "paquete", "proveedor_sugerido": "Java", "activo": True},
    {"producto": "Vasos desechables", "unidad_default": "paquete", "proveedor_sugerido": "Java", "activo": True},
    {"producto": "Charolas", "unidad_default": "paquete", "proveedor_sugerido": "Java", "activo": True},
    {"producto": "Bolsas", "unidad_default": "paquete", "proveedor_sugerido": "Java", "activo": True},
    {"producto": "Papel aluminio / film", "unidad_default": "rollo", "proveedor_sugerido": "Java", "activo": True},
    {"producto": "Cloro / limpiador", "unidad_default": "litro", "proveedor_sugerido": "3B", "activo": True},
    {"producto": "Jabon trastes", "unidad_default": "litro", "proveedor_sugerido": "3B", "activo": True},
]

CATEGORIAS_COMPRAS = [
    "producto final",
    "empleados",
    "empaques",
    "mantenimiento",
    "operación",
    "limpieza",
    "utensilio",
]

def migrate_legacy_purchase_tomato_products(df):
    migrated = False
    for legacy_name, current_name in (
        ("Tomate / jitomate", "Jitomate"),
        ("Tomatillo", "Tomate verde"),
    ):
        legacy_mask = df["producto"].str.casefold() == legacy_name.casefold()
        if not legacy_mask.any():
            continue

        legacy_row = df.loc[legacy_mask].iloc[0].copy()
        current_mask = df["producto"].str.casefold() == current_name.casefold()
        if not current_mask.any():
            new_row = legacy_row.copy()
            new_row["producto"] = current_name
            new_row["categoria"] = infer_purchase_category(current_name)
            new_row["activo"] = True
            df = pd.concat([df, new_row.to_frame().T], ignore_index=True)
            migrated = True

        legacy_mask = df["producto"].str.casefold() == legacy_name.casefold()
        if df.loc[legacy_mask, "activo"].apply(normalize_bool).any():
            df.loc[legacy_mask, "activo"] = False
            migrated = True

    return df, migrated

def infer_purchase_category(product):
    normalized = normalize_kyte_text(product)
    if "sueldo" in normalized or "nomina" in normalized or "empleado" in normalized:
        return "empleados"
    if any(term in normalized for term in ("servilleta", "vaso", "charola", "bolsa", "aluminio", "film", "empaque")):
        return "empaques"
    if any(term in normalized for term in ("cloro", "limpiador", "jabon", "detergente", "limpieza")):
        return "limpieza"
    if any(term in normalized for term in ("utensilio", "olla", "sarten", "cuchillo", "cuchara", "espatula")):
        return "utensilio"
    if any(term in normalized for term in ("mantenimiento", "reparacion", "gasolina", "refaccion", "servicio electrico")):
        return "mantenimiento"
    if any(term in normalized for term in ("electricidad", "luz", "internet", "telefono", "renta", "agua potable", "gas estacionario")):
        return "operación"
    return "producto final"

PURCHASE_COLUMNS = [
    "compra_id",
    "ticket_id",
    "fecha_compra",
    "turno",
    "fecha_hora_registro",
    "proveedor",
    "proveedor_detalle",
    "forma_pago",
    "producto",
    "categoria",
    "unidad_medida",
    "cantidad",
    "precio_total",
    "costo_unitario",
    "colaborador",
    "registrado_por",
    "nota",
    "sincronizado_gsheets",
]

def load_purchase_catalog(include_inactive=False):
    cols = ["producto", "categoria", "unidad_default", "proveedor_sugerido", "activo"]
    if not PURCHASE_CATALOG_FILE.exists():
        df = pd.DataFrame(DEFAULT_PURCHASE_CATALOG)
        df["categoria"] = df["producto"].apply(infer_purchase_category)
        df.to_csv(PURCHASE_CATALOG_FILE, index=False, encoding="utf-8-sig")
        category_column_missing = False
    else:
        df = pd.read_csv(PURCHASE_CATALOG_FILE)
        category_column_missing = "categoria" not in df.columns
        for c in cols:
            if c not in df.columns:
                df[c] = True if c == "activo" else ""
        df["activo"] = df["activo"].apply(normalize_bool)
        df["producto"] = df["producto"].astype(str).str.strip()
        df["categoria"] = df.apply(
            lambda row: str(row["categoria"]).strip()
            if str(row["categoria"]).strip() in CATEGORIAS_COMPRAS
            else infer_purchase_category(row["producto"]),
            axis=1,
        )
        df = df[df["producto"] != ""].drop_duplicates(subset=["producto"], keep="first")
    df, tomato_catalog_changed = migrate_legacy_purchase_tomato_products(df)
    salary_item = df["producto"].str.casefold() == "sueldos"
    catalog_changed = (
        category_column_missing
        or tomato_catalog_changed
        or not salary_item.any()
        or not df.loc[salary_item, "activo"].apply(normalize_bool).all()
    )
    if salary_item.any():
        df.loc[salary_item, ["categoria", "unidad_default", "proveedor_sugerido", "activo"]] = [
            "empleados", "pago", "Sueldos", True,
        ]
    else:
        df = pd.concat([df, pd.DataFrame([{
            "producto": "Sueldos",
            "categoria": "empleados",
            "unidad_default": "pago",
            "proveedor_sugerido": "Sueldos",
            "activo": True,
        }])], ignore_index=True)
    if catalog_changed:
        save_purchase_catalog(df)
    if not include_inactive:
        df = df[df["activo"]].copy()
    return df.sort_values("producto", key=lambda s: s.str.lower()).reset_index(drop=True)

def save_purchase_catalog(df):
    cols = ["producto", "categoria", "unidad_default", "proveedor_sugerido", "activo"]
    clean = df.copy()
    for c in cols:
        if c not in clean.columns:
            clean[c] = (
                clean["producto"].apply(infer_purchase_category)
                if c == "categoria" and "producto" in clean.columns
                else True if c == "activo" else ""
            )
    clean["producto"] = clean["producto"].astype(str).str.strip()
    clean = clean[clean["producto"] != ""].drop_duplicates(subset=["producto"], keep="first")
    clean["categoria"] = clean.apply(
        lambda row: str(row["categoria"]).strip()
        if str(row["categoria"]).strip() in CATEGORIAS_COMPRAS
        else infer_purchase_category(row["producto"]),
        axis=1,
    )
    clean["activo"] = clean["activo"].apply(normalize_bool)
    clean[cols].to_csv(PURCHASE_CATALOG_FILE, index=False, encoding="utf-8-sig")

def purchase_category_map():
    catalog = load_purchase_catalog(include_inactive=True)
    return {
        str(row["producto"]).strip().casefold(): str(row["categoria"]).strip()
        for _, row in catalog.iterrows()
    }

def purchase_category_for_product(product):
    return purchase_category_map().get(
        str(product).strip().casefold(),
        infer_purchase_category(product),
    )

def add_item_to_purchase_catalog(producto, unidad_default="kg", proveedor_sugerido="Otro"):
    producto_clean = str(producto).strip()
    if not producto_clean:
        return
    df = load_purchase_catalog(include_inactive=True)
    exists_mask = df["producto"].str.lower() == producto_clean.lower()
    if exists_mask.any():
        df.loc[exists_mask, "activo"] = True
        if not str(df.loc[exists_mask, "categoria"].iloc[0]).strip():
            df.loc[exists_mask, "categoria"] = infer_purchase_category(producto_clean)
        if unidad_default:
            df.loc[exists_mask, "unidad_default"] = unidad_default
    else:
        new_row = pd.DataFrame([{
            "producto": producto_clean,
            "categoria": infer_purchase_category(producto_clean),
            "unidad_default": unidad_default or "kg",
            "proveedor_sugerido": proveedor_sugerido or "Otro",
            "activo": True,
        }])
        df = pd.concat([df, new_row], ignore_index=True)
    save_purchase_catalog(df)

def load_purchase_suppliers(include_inactive=False):
    columns = ["proveedor", "activo"]
    if not PURCHASE_SUPPLIERS_FILE.exists():
        df = pd.DataFrame({
            "proveedor": DEFAULT_PROVEEDORES_COMPRAS,
            "activo": True,
        })
        df.to_csv(PURCHASE_SUPPLIERS_FILE, index=False, encoding="utf-8-sig")
    else:
        df = pd.read_csv(PURCHASE_SUPPLIERS_FILE)
        for column in columns:
            if column not in df.columns:
                df[column] = True if column == "activo" else ""
    salary_supplier = df["proveedor"].astype(str).str.strip().str.casefold() == "sueldos"
    supplier_catalog_changed = not salary_supplier.any()
    if salary_supplier.any():
        supplier_catalog_changed = not df.loc[salary_supplier, "activo"].apply(normalize_bool).all()
        df.loc[salary_supplier, "activo"] = True
        df.loc[salary_supplier, "proveedor"] = "Sueldos"
    else:
        df = pd.concat([df, pd.DataFrame([{"proveedor": "Sueldos", "activo": True}])], ignore_index=True)
    if supplier_catalog_changed:
        df[columns].to_csv(PURCHASE_SUPPLIERS_FILE, index=False, encoding="utf-8-sig")
    df["proveedor"] = df["proveedor"].astype("string").fillna("").str.strip()
    df["activo"] = df["activo"].apply(normalize_bool)
    df = df[
        (df["proveedor"] != "")
        & (df["proveedor"].str.casefold() != OTRO_PROVEEDOR.casefold())
    ].copy()
    df["_proveedor_normalizado"] = df["proveedor"].str.casefold()
    df = df.drop_duplicates(subset=["_proveedor_normalizado"], keep="first").drop(
        columns=["_proveedor_normalizado"]
    )
    if not include_inactive:
        df = df[df["activo"]].copy()
    return df.sort_values("proveedor", key=lambda values: values.str.lower()).reset_index(drop=True)

def save_purchase_suppliers(df):
    clean = df.copy()
    for column in ["proveedor", "activo"]:
        if column not in clean.columns:
            clean[column] = True if column == "activo" else ""
    clean["proveedor"] = clean["proveedor"].astype("string").fillna("").str.strip()
    clean = clean[clean["proveedor"] != ""].copy()
    if clean.empty:
        return False, "Agrega al menos un proveedor al diccionario."
    if clean["proveedor"].str.casefold().eq(OTRO_PROVEEDOR.casefold()).any():
        return False, f"{OTRO_PROVEEDOR} es una opción especial y no se agrega al diccionario."
    if clean["proveedor"].str.casefold().duplicated().any():
        return False, "Hay proveedores repetidos; usa un solo nombre para cada proveedor."
    clean["activo"] = clean["activo"].apply(normalize_bool)
    if not clean["activo"].any():
        return False, "Activa al menos un proveedor para que aparezca en el formulario."
    clean[["proveedor", "activo"]].to_csv(
        PURCHASE_SUPPLIERS_FILE,
        index=False,
        encoding="utf-8-sig",
    )
    return True, "Diccionario de proveedores actualizado."

def get_streamlit_secret_section(name):
    try:
        return st.secrets[name]
    except (FileNotFoundError, KeyError):
        return None

def has_streamlit_deployment_secrets():
    return any(
        get_streamlit_secret_section(section) is not None
        for section in ("auth", "app_access", "gcp_service_account", "google_sheets")
    )

def require_streamlit_cloud_access():
    if not has_streamlit_deployment_secrets():
        return

    auth_config = get_streamlit_secret_section("auth")
    access_config = get_streamlit_secret_section("app_access")
    if auth_config is None or access_config is None:
        st.error(
            "El acceso web esta bloqueado hasta configurar [auth] y [app_access] "
            "en Streamlit secrets."
        )
        st.stop()

    allowed_emails = access_config.get("allowed_emails", [])
    if not isinstance(allowed_emails, list) or not allowed_emails:
        st.error("Configura una lista no vacia app_access.allowed_emails en Streamlit secrets.")
        st.stop()

    if not st.user.is_logged_in:
        st.title("La Flauteria POS")
        st.info("Inicia sesion con una cuenta Google autorizada para usar la aplicacion.")
        st.button("Iniciar sesion con Google", on_click=st.login)
        st.stop()

    user_email = str(st.user.get("email", "")).strip().lower()
    allowed_emails = {str(email).strip().lower() for email in allowed_emails}
    if user_email not in allowed_emails:
        st.error("Tu cuenta Google no esta autorizada para usar esta aplicacion.")
        st.button("Cerrar sesion", on_click=st.logout)
        st.stop()

    st.sidebar.caption(f"Sesion: {user_email}")
    st.sidebar.button("Cerrar sesion", on_click=st.logout)

def load_gsheets_config():
    default_cfg = {
        "enabled": False,
        "sheet_id_or_url": "",
        "worksheet_name": "Compras_Proveedores",
    }
    secret_cfg = get_streamlit_secret_section("google_sheets")
    if secret_cfg is not None:
        default_cfg.update(dict(secret_cfg))
        return default_cfg
    if not GSHEETS_CONFIG_FILE.exists():
        return default_cfg
    import json
    with open(GSHEETS_CONFIG_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Configuracion invalida en {GSHEETS_CONFIG_FILE}: se esperaba un objeto JSON.")
    default_cfg.update(data)
    return default_cfg

def load_gsheets_credentials(Credentials, scopes):
    service_account_info = get_streamlit_secret_section("gcp_service_account")
    if service_account_info is not None:
        return Credentials.from_service_account_info(dict(service_account_info), scopes=scopes)
    if GSHEETS_CREDS_FILE.is_file():
        return Credentials.from_service_account_file(str(GSHEETS_CREDS_FILE), scopes=scopes)
    return None

def production_column_for_item(item):
    return f"{item['producto']} ({item['unidad']})"

def inventory_column_for_item(item, momento):
    return f"{item['producto']} ({item['unidad']}) - {momento}"

PRODUCTION_SHEET_COLUMNS = (
    ["fecha"]
    + [production_column_for_item(item) for item in PRODUCTION_ITEMS]
    + ["registrado_por", "fecha_hora_registro"]
)
INVENTORY_STAGES = ["Inicio del día", "Fin del día"]
INVENTORY_VALUE_COLUMNS = [
    inventory_column_for_item(item, momento)
    for item in PRODUCTION_ITEMS
    for momento in INVENTORY_STAGES
]
INVENTORY_SHEET_COLUMNS = [
    "fecha",
    *INVENTORY_VALUE_COLUMNS,
    "registrado_por",
    "fecha_hora_registro",
]
ATTENDANCE_SHEET_COLUMNS = [
    "registro_id", "fecha", "colaborador", "hora_entrada", "hora_salida",
    "horas_trabajadas", "registrado_por", "fecha_hora_registro",
]
FIDELITY_SHEET_COLUMNS = [
    "visita_id", "telefono", "nombre", "fecha", "fecha_hora", "registrado_por",
]
KYTE_RECIPE_SHEET_COLUMNS = [
    "producto_final", "insumo_preparado", "cantidad_por_unidad", "unidad_consumo",
]
INTERNAL_FINAL_CONSUMPTION_SHEET_COLUMNS = [
    "consumo_id", "fecha", "colaborador", "producto_final", "cantidad",
    "monto_unitario", "monto_total", "registrado_por", "fecha_hora_registro",
]
INTERNAL_PREPARED_CONSUMPTION_SHEET_COLUMNS = [
    "consumo_id", "fecha", "colaborador", "insumo_preparado", "detalle",
    "cantidad", "unidad", "registrado_por", "fecha_hora_registro",
]

def get_named_gsheets_worksheet(sheet_url, worksheet_name, columns):
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError:
        return None, "Faltan librerias gspread / google-auth."

    try:
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = load_gsheets_credentials(Credentials, scopes)
        if creds is None:
            return None, (
                "Faltan credenciales: configura `gcp_service_account` en Streamlit secrets "
                "o coloca `data/google_service_account.json` para desarrollo local."
            )
        client = gspread.authorize(creds)
        spreadsheet = client.open_by_url(sheet_url)
        try:
            worksheet = spreadsheet.worksheet(worksheet_name)
        except gspread.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(
                title=worksheet_name,
                rows=2000,
                cols=len(columns),
            )

        header = [str(column).strip() for column in worksheet.row_values(1)]
        if not header:
            worksheet.append_row(columns, value_input_option="RAW")
        else:
            missing_columns = [column for column in columns if column not in header]
            if missing_columns:
                updated_header = header + missing_columns
                if len(updated_header) > worksheet.col_count:
                    worksheet.resize(cols=len(updated_header))
                worksheet.update([updated_header], "A1", value_input_option="RAW")
        return worksheet, None
    except Exception as error:
        return None, f"Error conectando a {worksheet_name} en Google Sheets: {error}"

def normalize_production_records(dataframe):
    columns = PRODUCTION_SHEET_COLUMNS
    if dataframe.empty or "fecha" not in dataframe.columns:
        return pd.DataFrame(columns=columns)

    source = dataframe.copy()
    source["fecha"] = pd.to_datetime(source["fecha"], errors="coerce").dt.date
    source = source[source["fecha"].notna()].copy()
    if source.empty:
        return pd.DataFrame(columns=columns)

    product_columns = {
        item["producto"]: production_column_for_item(item)
        for item in PRODUCTION_ITEMS
    }
    is_legacy_format = {"producto_preparado", "cantidad"}.issubset(source.columns)
    rows = []
    for production_date, day_records in source.groupby("fecha", sort=True):
        record = {column: "" for column in columns}
        record["fecha"] = production_date.isoformat()
        if is_legacy_format:
            for _, old_record in day_records.iterrows():
                product = str(old_record["producto_preparado"]).strip()
                product_column = product_columns.get(product)
                if product_column:
                    quantity = pd.to_numeric(old_record["cantidad"], errors="coerce")
                    if pd.notna(quantity):
                        record[product_column] = float(quantity)
        else:
            for item in PRODUCTION_ITEMS:
                product_column = production_column_for_item(item)
                source_column = (
                    product_column
                    if product_column in day_records.columns
                    else item["producto"]
                )
                if source_column not in day_records.columns:
                    continue
                non_empty = day_records[source_column].dropna()
                non_empty = non_empty[non_empty.astype(str).str.strip() != ""]
                if not non_empty.empty:
                    record[product_column] = pd.to_numeric(
                        non_empty.iloc[-1],
                        errors="coerce",
                    )

        for column in ("registrado_por", "fecha_hora_registro"):
            if column in day_records.columns:
                non_empty = day_records[column].dropna()
                non_empty = non_empty[non_empty.astype(str).str.strip() != ""]
                if not non_empty.empty:
                    record[column] = str(non_empty.iloc[-1])
        if "registrado_por" not in day_records.columns and "empleado" in day_records.columns:
            non_empty = day_records["empleado"].dropna()
            if not non_empty.empty:
                record["registrado_por"] = str(non_empty.iloc[-1])
        rows.append(record)

    return pd.DataFrame(rows, columns=columns)

def normalize_inventory_records(dataframe):
    columns = INVENTORY_SHEET_COLUMNS
    if dataframe.empty or "fecha" not in dataframe.columns:
        return pd.DataFrame(columns=columns)

    source = dataframe.copy()
    source["fecha"] = pd.to_datetime(source["fecha"], errors="coerce").dt.date
    source = source[source["fecha"].notna()].copy()
    rows = []
    for inventory_date, day_records in source.groupby("fecha", sort=True):
        record = {column: "" for column in columns}
        record["fecha"] = inventory_date.isoformat()
        for column in INVENTORY_VALUE_COLUMNS:
            if column not in day_records.columns:
                continue
            values = day_records[column].dropna()
            values = values[values.astype(str).str.strip() != ""]
            if not values.empty:
                value = pd.to_numeric(values.iloc[-1], errors="coerce")
                if pd.notna(value):
                    record[column] = float(value)
        for column in ["registrado_por", "fecha_hora_registro"]:
            if column in day_records.columns:
                values = day_records[column].dropna()
                values = values[values.astype(str).str.strip() != ""]
                if not values.empty:
                    record[column] = str(values.iloc[-1])
        rows.append(record)
    return pd.DataFrame(rows, columns=columns)

def migrate_production_worksheet(worksheet):
    values = worksheet.get_all_values()
    headers = [str(value).strip() for value in (values[0] if values else [])]
    if not headers:
        worksheet.append_row(PRODUCTION_SHEET_COLUMNS, value_input_option="RAW")
        return

    records = [
        dict(zip(headers, row + [""] * max(0, len(headers) - len(row))))
        for row in values[1:]
        if any(str(value).strip() for value in row)
    ]
    daily = normalize_production_records(pd.DataFrame(records))
    data_row_count = len(records)
    if headers == PRODUCTION_SHEET_COLUMNS and len(daily) == data_row_count:
        return

    matrix = [PRODUCTION_SHEET_COLUMNS]
    for record in daily.to_dict("records"):
        matrix.append([
            value.isoformat() if isinstance(value, date)
            else "" if pd.isna(value)
            else value
            for value in [record.get(column, "") for column in PRODUCTION_SHEET_COLUMNS]
        ])
    worksheet.resize(
        rows=max(worksheet.row_count, len(matrix)),
        cols=max(worksheet.col_count, len(PRODUCTION_SHEET_COLUMNS)),
    )
    worksheet.update(matrix, "A1", value_input_option="RAW")
    worksheet.resize(
        rows=max(1, len(matrix)),
        cols=len(PRODUCTION_SHEET_COLUMNS),
    )

def get_production_worksheet():
    worksheet, error = get_named_gsheets_worksheet(
        PRODUCTION_SHEET_URL,
        PRODUCTION_WORKSHEET_NAME,
        PRODUCTION_SHEET_COLUMNS,
    )
    if error:
        return None, error
    try:
        migrate_production_worksheet(worksheet)
    except Exception as migration_error:
        return None, f"No se pudo migrar la hoja a una fila por día: {migration_error}"
    return worksheet, None

def get_inventory_worksheet():
    return get_named_gsheets_worksheet(
        PRODUCTION_SHEET_URL,
        INVENTORY_WORKSHEET_NAME,
        INVENTORY_SHEET_COLUMNS,
    )

def get_attendance_worksheet():
    return get_named_gsheets_worksheet(
        ATTENDANCE_SHEET_URL,
        ATTENDANCE_WORKSHEET_NAME,
        ATTENDANCE_SHEET_COLUMNS,
    )

def get_fidelity_worksheet():
    return get_named_gsheets_worksheet(
        FIDELITY_SHEET_URL,
        FIDELITY_WORKSHEET_NAME,
        FIDELITY_SHEET_COLUMNS,
    )

def get_kyte_recipes_worksheet():
    return get_named_gsheets_worksheet(
        PRODUCTION_SHEET_URL,
        KYTE_RECIPES_WORKSHEET_NAME,
        KYTE_RECIPE_SHEET_COLUMNS,
    )

def get_gsheets_worksheet():
    cfg = load_gsheets_config()
    if not cfg.get("enabled") or not cfg.get("sheet_id_or_url", "").strip():
        return None, "Google Sheets no esta activado en la configuracion."
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError:
        return None, "Faltan librerias gspread / google-auth (ejecuta el .bat actualizado)."

    try:
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = load_gsheets_credentials(Credentials, scopes)
        if creds is None:
            return None, (
                "Faltan credenciales: configura `gcp_service_account` en Streamlit secrets "
                "o coloca `data/google_service_account.json` para desarrollo local."
            )
        client = gspread.authorize(creds)
        target = cfg["sheet_id_or_url"].strip()
        if target.startswith("http://") or target.startswith("https://"):
            sh = client.open_by_url(target)
        else:
            sh = client.open_by_key(target)

        ws_name = cfg.get("worksheet_name", "Compras_Proveedores").strip() or "Compras_Proveedores"
        try:
            ws = sh.worksheet(ws_name)
        except gspread.WorksheetNotFound:
            ws = sh.add_worksheet(title=ws_name, rows=2000, cols=len(PURCHASE_COLUMNS))

        existing_header = [str(column).strip() for column in ws.row_values(1)]
        turno_was_missing = bool(existing_header) and "turno" not in existing_header
        if not existing_header:
            ws.append_row(PURCHASE_COLUMNS, value_input_option="RAW")
        else:
            if "colaborador" not in existing_header and "empleado" in existing_header:
                existing_header[existing_header.index("empleado")] = "colaborador"
                ws.update([existing_header], "A1", value_input_option="RAW")
            missing_columns = [column for column in PURCHASE_COLUMNS if column not in existing_header]
            if missing_columns:
                updated_header = existing_header + missing_columns
                if len(updated_header) > ws.col_count:
                    ws.resize(cols=len(updated_header))
                ws.update([updated_header], "A1", value_input_option="RAW")
            if turno_was_missing:
                updated_sheet_header = [str(column).strip() for column in ws.row_values(1)]
                sheet_rows = ws.get_all_values()
                turno_column = updated_sheet_header.index("turno")
                turno_letter = column_number_to_letters(turno_column + 1)
                updates = [
                    {
                        "range": f"{turno_letter}{row_number}",
                        "values": [[FIRST_SHIFT]],
                    }
                    for row_number, row in enumerate(sheet_rows[1:], start=2)
                    if len(row) <= turno_column or not str(row[turno_column]).strip()
                ]
                if updates:
                    ws.batch_update(updates, value_input_option="RAW")
        return ws, None
    except Exception as e:
        return None, f"Error conectando a Google Sheets: {e}"

CASH_CUT_FIELDS = [
    "corte_id",
    "fecha_hora",
    "colaborador",
    "dinero_inicial",
    "venta_total",
    "venta_efectivo",
    "venta_terminal",
    "venta_transferencia",
    "compras_caja_registradora",
    "efectivo_esperado",
    "efectivo_contado",
    "sobrante_faltante",
    "nota",
    "telegram_estado",
]
CASH_CUTS_SHEET_COLUMNS = (
    ["fecha_corte"]
    + [f"manana_tarde_{column}" for column in CASH_CUT_FIELDS]
    + [f"noche_{column}" for column in CASH_CUT_FIELDS]
)

def cash_cut_sheet_prefix(turno):
    return "noche" if normalize_shift(turno) == SECOND_SHIFT else "manana_tarde"

def normalize_cash_cut_date(value):
    parsed = pd.to_datetime(value, errors="coerce")
    return "" if pd.isna(parsed) else parsed.date().isoformat()

def get_cash_cuts_worksheet():
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError:
        return None, "Faltan librerias gspread / google-auth."

    try:
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = load_gsheets_credentials(Credentials, scopes)
        if creds is None:
            return None, (
                "Faltan credenciales: configura `gcp_service_account` en Streamlit secrets "
                "o coloca `data/google_service_account.json` para desarrollo local."
            )
        client = gspread.authorize(creds)
        spreadsheet = client.open_by_url(CASH_CUTS_SHEET_URL)
        try:
            worksheet = spreadsheet.worksheet(CASH_CUTS_WORKSHEET_NAME)
        except gspread.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(
                title=CASH_CUTS_WORKSHEET_NAME,
                rows=2000,
                cols=len(CASH_CUTS_SHEET_COLUMNS),
            )

        header = [str(column).strip() for column in worksheet.row_values(1)]
        if not header:
            worksheet.append_row(CASH_CUTS_SHEET_COLUMNS, value_input_option="RAW")
        else:
            updated_header = list(header)
            if "corte_id" in updated_header and "manana_tarde_corte_id" not in updated_header:
                updated_header = [
                    f"manana_tarde_{column}" if column in CASH_CUT_FIELDS else column
                    for column in updated_header
                ]
            missing_columns = [
                column for column in CASH_CUTS_SHEET_COLUMNS
                if column not in updated_header
            ]
            if missing_columns or updated_header != header:
                updated_header.extend(missing_columns)
                if len(updated_header) > worksheet.col_count:
                    worksheet.resize(cols=len(updated_header))
                worksheet.update([updated_header], "A1", value_input_option="RAW")
        return worksheet, None
    except Exception as e:
        return None, f"Error conectando a la hoja de cortes de caja: {e}"

def append_cash_cut_to_gsheets(row_dict):
    worksheet, err = get_cash_cuts_worksheet()
    if worksheet is None:
        return False, err
    try:
        header = [str(column).strip() for column in worksheet.row_values(1)]
        if "fecha_corte" not in header:
            return False, "La hoja de cortes no tiene la columna fecha_corte."
        values_by_column = dict(row_dict)
        values_by_column["colaborador"] = row_dict.get("colaborador", row_dict.get("empleado", ""))
        values_by_column["venta_terminal"] = row_dict.get("venta_terminal", row_dict.get("venta_tarjeta", 0))
        turno = normalize_shift(row_dict.get("turno"))
        prefix = cash_cut_sheet_prefix(turno)
        cut_id_column = f"{prefix}_corte_id"
        cut_id = str(row_dict.get("corte_id", "")).strip()
        if cut_id_column not in header:
            return False, f"La hoja de cortes no tiene la columna {cut_id_column}."
        sheet_values = worksheet.get_all_values()
        date_index = header.index("fecha_corte")
        matching_rows = [
            row_number
            for row_number, values in enumerate(sheet_values[1:], start=2)
            if len(values) > date_index
            and normalize_cash_cut_date(values[date_index])
            == normalize_cash_cut_date(row_dict["fecha_corte"])
        ]
        if len(matching_rows) > 1:
            return False, f"Hay varias filas para {row_dict['fecha_corte']} en Google Sheets."

        values_by_column[f"{prefix}_corte_id"] = cut_id
        for column in CASH_CUT_FIELDS:
            prefixed_column = f"{prefix}_{column}"
            if prefixed_column not in header:
                return False, f"La hoja de cortes no tiene la columna {prefixed_column}."

        if matching_rows:
            sheet_row = matching_rows[0]
            row_values = list(sheet_values[sheet_row - 1])
            row_values.extend([""] * (len(header) - len(row_values)))
            current_cut_id = str(row_values[header.index(cut_id_column)]).strip()
            if current_cut_id:
                if current_cut_id == cut_id:
                    return True, "El corte ya estaba guardado en Google Sheets."
                return False, f"Ya existe un corte de {turno} para esa fecha en Google Sheets."
        else:
            sheet_row = len(sheet_values) + 1
            row_values = [""] * len(header)
            row_values[date_index] = str(row_dict["fecha_corte"])

        for column in CASH_CUT_FIELDS:
            row_values[header.index(f"{prefix}_{column}")] = values_by_column.get(column, "")
        row_values[date_index] = str(row_dict["fecha_corte"])
        worksheet.update(
            [row_values],
            f"A{sheet_row}",
            value_input_option="USER_ENTERED",
        )
        return True, "Corte guardado en Google Sheets."
    except Exception as e:
        return False, f"Error escribiendo el corte en Google Sheets: {e}"

def delete_cash_cut_from_gsheets(corte_id, turno=FIRST_SHIFT):
    worksheet, err = get_cash_cuts_worksheet()
    if worksheet is None:
        return False, err
    try:
        header = [str(column).strip() for column in worksheet.row_values(1)]
        prefix = cash_cut_sheet_prefix(turno)
        cut_id_column = f"{prefix}_corte_id"
        other_prefix = "noche" if prefix == "manana_tarde" else "manana_tarde"
        other_cut_id_column = f"{other_prefix}_corte_id"
        if cut_id_column not in header:
            return False, f"La hoja no tiene la columna {cut_id_column}; no se eliminó ningún registro."
        id_column_values = worksheet.col_values(header.index(cut_id_column) + 1)
        matching_rows = [
            row_number
            for row_number, value in enumerate(id_column_values[1:], start=2)
            if str(value).strip() == str(corte_id).strip()
        ]
        if not matching_rows:
            return True, f"El corte {corte_id} ya no estaba en Google Sheets."
        if len(matching_rows) > 1:
            return False, f"Hay varias filas con el ID {corte_id} en Google Sheets; no se eliminó ninguna."
        row_number = matching_rows[0]
        row_values = worksheet.row_values(row_number)
        row_values.extend([""] * (len(header) - len(row_values)))
        other_cut_id = (
            str(row_values[header.index(other_cut_id_column)]).strip()
            if other_cut_id_column in header
            else ""
        )
        if not other_cut_id:
            worksheet.delete_rows(row_number)
        else:
            for column in CASH_CUT_FIELDS:
                sheet_column = f"{prefix}_{column}"
                if sheet_column in header:
                    row_values[header.index(sheet_column)] = ""
            worksheet.update(
                [row_values],
                f"A{row_number}",
                value_input_option="RAW",
            )
        return True, "Corte eliminado de Google Sheets."
    except Exception as e:
        return False, f"Error eliminando el corte de Google Sheets: {e}"

def append_purchase_to_gsheets(row_dict):
    ws, err = get_gsheets_worksheet()
    if ws is None:
        return False, err
    try:
        header = [str(column).strip() for column in ws.row_values(1)]
        values_by_column = dict(row_dict)
        values_by_column["sincronizado_gsheets"] = "Si"
        values = [
            values_by_column.get(column) if column in PURCHASE_COLUMNS else None
            for column in header
        ]
        ws.append_row(values, value_input_option="USER_ENTERED")
        return True, "Guardado en Google Sheets"
    except Exception as e:
        return False, f"Error escribiendo fila en Google Sheets: {e}"

def delete_purchase_from_gsheets(compra_id):
    ws, err = get_gsheets_worksheet()
    if ws is None:
        return False, err
    try:
        header = [str(column).strip() for column in ws.row_values(1)]
        if "compra_id" not in header:
            return False, "La hoja no tiene la columna compra_id; no se eliminó ningún registro."
        id_column_values = ws.col_values(header.index("compra_id") + 1)
        matching_rows = [
            row_number
            for row_number, value in enumerate(id_column_values[1:], start=2)
            if str(value).strip() == str(compra_id).strip()
        ]
        if not matching_rows:
            return True, f"La compra {compra_id} ya no estaba en Google Sheets."
        if len(matching_rows) > 1:
            return False, f"Hay varias filas con el ID {compra_id} en Google Sheets; no se eliminó ninguna."
        ws.delete_rows(matching_rows[0])
        return True, "Compra eliminada de Google Sheets."
    except Exception as e:
        return False, f"Error eliminando la compra de Google Sheets: {e}"

def update_purchase_in_gsheets(compra_id, updates):
    ws, err = get_gsheets_worksheet()
    if ws is None:
        return False, err
    try:
        header = [str(column).strip() for column in ws.row_values(1)]
        if "compra_id" not in header:
            return False, "La hoja no tiene la columna compra_id; no se actualizó ningún registro."
        id_column_values = ws.col_values(header.index("compra_id") + 1)
        matching_rows = [
            row_number
            for row_number, value in enumerate(id_column_values[1:], start=2)
            if str(value).strip() == str(compra_id).strip()
        ]
        if len(matching_rows) != 1:
            return False, (
                f"No se encontró una fila única para {compra_id} en Google Sheets; "
                "no se actualizó el respaldo local."
            )
        sheet_row = matching_rows[0]
        missing_columns = [column for column in updates if column not in header]
        if missing_columns:
            return False, (
                "Faltan columnas en Google Sheets: "
                + ", ".join(missing_columns)
                + "; no se actualizó el registro."
            )
        from gspread.utils import rowcol_to_a1
        batch_updates = []
        for column, value in updates.items():
            if isinstance(value, (date, datetime)):
                value = value.isoformat()
            cell = rowcol_to_a1(sheet_row, header.index(column) + 1)
            batch_updates.append({"range": cell, "values": [[value]]})
        ws.batch_update(batch_updates, value_input_option="USER_ENTERED")
        return True, "Compra actualizada en Google Sheets."
    except Exception as e:
        return False, f"Error actualizando la compra en Google Sheets: {e}"

def sync_purchase_categories_to_sheet(category_by_product):
    worksheet, error = get_gsheets_worksheet()
    if worksheet is None:
        return False, 0, error
    try:
        headers = [str(column).strip() for column in worksheet.row_values(1)]
        if "producto" not in headers or "categoria" not in headers:
            return False, 0, "La hoja debe contener las columnas producto y categoria."
        rows = worksheet.get_all_values()
        from gspread.utils import rowcol_to_a1
        product_column = headers.index("producto")
        category_column = headers.index("categoria")
        updates = []
        for row_number, row in enumerate(rows[1:], start=2):
            product = row[product_column].strip() if len(row) > product_column else ""
            category = category_by_product.get(product.casefold())
            current_category = row[category_column].strip() if len(row) > category_column else ""
            if category and current_category != category:
                updates.append({
                    "range": rowcol_to_a1(row_number, category_column + 1),
                    "values": [[category]],
                })
        if updates:
            worksheet.batch_update(updates, value_input_option="RAW")
        return True, len(updates), None
    except Exception as error:
        return False, 0, f"Error actualizando categorías en Google Sheets: {error}"

def update_purchase_category_history():
    catalog = load_purchase_catalog(include_inactive=True)
    category_by_product = {
        str(row["producto"]).strip().casefold(): str(row["categoria"]).strip()
        for _, row in catalog.iterrows()
    }
    original_categories = {}
    if PURCHASES_FILE.exists():
        original_purchases = pd.read_csv(PURCHASES_FILE)
        if "compra_id" in original_purchases.columns and "categoria" in original_purchases.columns:
            original_categories = dict(zip(
                original_purchases["compra_id"].fillna("").astype(str).str.strip(),
                original_purchases["categoria"].fillna("").astype(str).str.strip(),
            ))
    purchases = load_purchases()
    local_updates = 0
    for index, row in purchases.iterrows():
        category = category_by_product.get(str(row["producto"]).strip().casefold())
        if category:
            stored_category = original_categories.get(str(row["compra_id"]).strip(), "")
            if stored_category != category:
                local_updates += 1
            if str(row["categoria"]).strip() != category:
                purchases.at[index, "categoria"] = category
    if local_updates:
        purchases.to_csv(PURCHASES_FILE, index=False, encoding="utf-8-sig")
    sheet_ok, sheet_updates, sheet_error = sync_purchase_categories_to_sheet(
        category_by_product
    )
    return local_updates, sheet_ok, sheet_updates, sheet_error

def sync_pending_purchases_to_gsheets():
    df = load_purchases()
    if df.empty:
        return 0, "No hay compras registradas."
    pending_mask = df["sincronizado_gsheets"].astype(str).str.lower() != "si"
    pending_df = df[pending_mask]
    if pending_df.empty:
        return 0, "Todas las compras ya estan sincronizadas."
    ws, err = get_gsheets_worksheet()
    if ws is None:
        return 0, err
    synced_count = 0
    for idx in pending_df.index:
        row_dict = df.loc[idx].to_dict()
        row_dict["fecha_compra"] = str(row_dict["fecha_compra"])
        ok, msg = append_purchase_to_gsheets(row_dict)
        if ok:
            df.at[idx, "sincronizado_gsheets"] = "Si"
            synced_count += 1
        else:
            df.to_csv(PURCHASES_FILE, index=False, encoding="utf-8-sig")
            return synced_count, msg
    df.to_csv(PURCHASES_FILE, index=False, encoding="utf-8-sig")
    return synced_count, f"Se sincronizaron {synced_count} compras a Google Sheets."

def load_purchases():
    if not PURCHASES_FILE.exists():
        return pd.DataFrame(columns=PURCHASE_COLUMNS)
    df = pd.read_csv(PURCHASES_FILE)
    legacy_turno_column = "turno" not in df.columns
    if "colaborador" not in df.columns:
        df["colaborador"] = df["empleado"] if "empleado" in df.columns else ""
    elif "empleado" in df.columns:
        collaborator_values = df["colaborador"].fillna("").astype(str).str.strip()
        legacy_values = df["empleado"].fillna("").astype(str).str.strip()
        df["colaborador"] = collaborator_values.where(collaborator_values != "", legacy_values)
    if "empleado" in df.columns:
        df = df.drop(columns=["empleado"])
    missing_columns = [column for column in PURCHASE_COLUMNS if column not in df.columns]
    for col in PURCHASE_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    df["categoria"] = df["categoria"].astype("object").fillna("").astype(str)
    category_by_product = purchase_category_map()
    blank_categories = df["categoria"].isna() | df["categoria"].astype(str).str.strip().eq("")
    inferred_categories = df["producto"].astype(str).str.strip().str.casefold().map(
        category_by_product
    )
    df.loc[blank_categories, "categoria"] = inferred_categories[blank_categories]
    df.loc[blank_categories & df["categoria"].isna(), "categoria"] = df.loc[
        blank_categories & df["categoria"].isna(), "producto"
    ].apply(infer_purchase_category)
    blank_turnos = df["turno"].isna() | df["turno"].astype(str).str.strip().eq("")
    df["turno"] = df["turno"].apply(normalize_shift)
    if missing_columns or legacy_turno_column or blank_turnos.any() or blank_categories.any():
        df.to_csv(PURCHASES_FILE, index=False, encoding="utf-8-sig")
    df["fecha_compra"] = pd.to_datetime(df["fecha_compra"], errors="coerce").dt.date
    for num_col in ["cantidad", "precio_total", "costo_unitario"]:
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce").fillna(0.0)
    return df

RECIPE_COST_HISTORY_COLUMNS = [
    "costeo_id",
    "tipo",
    "categoria",
    "producto",
    "fecha_registro",
    "rendimiento",
    "unidad_rendimiento",
    "costo_total",
    "costo_unitario",
    "precio_venta",
    "ingredientes_json",
]

RECIPES_TO_COST = [
    "Pollo preparado",
    "Tinga",
    "Cochinita",
    "Papa con chorizo",
    "Salsa suiza",
    "Salsa verde de flautas",
    "Birria",
    "Salsa para enchiladas",
    "Totopos",
]

COSTING_PRODUCT_GROUPS = {
    "Flautas": {
        "title": "Flautas",
        "table": "flautas",
        "unit": "pieza",
        "products": [
            "Flauta de pollo",
            "Flauta de papa",
            "Flauta de tinga",
            "Flauta de cochinita",
            "Flauta de queso",
        ],
    },
    "Torta de chilaquiles": {
        "title": "Chilaquiles suizos y torta de chilaquiles",
        "table": "chilaquiles",
        "unit": "pieza",
        "products": ["Chilaquiles suizos", "Torta de chilaquiles"],
    },
    "Enchiladas suizas y enfrijoladas": {
        "title": "Enchiladas suizas y enfrijoladas",
        "table": "flautas",
        "unit": "porción",
        "products": ["Enchiladas suizas", "Enfrijoladas"],
    },
    "Birria y quesabirrias": {
        "title": "Birria y quesabirrias",
        "table": "birria",
        "unit": "porción",
        "products": ["Vaso de birria", "Quesabirria"],
    },
    "Aguas": {
        "title": "Aguas",
        "table": "aguas",
        "unit": "pieza",
        "products": [f"Agua de {flavor.lower()}" for flavor in SABORES_AGUA],
    },
    "Bolis": {
        "title": "Bolis",
        "table": "bolis",
        "unit": "pieza",
        "products": [f"Boli de {flavor.lower()}" for flavor in SABORES_BOLIS],
    },
}

COSTING_FINAL_TABLE_COLUMNS = {
    "flautas": [
        "Producto final",
        "Costo de tortilla",
        "Gramaje del relleno",
        "Costo de relleno",
        "Costo de freir",
        "Gramaje de la salsa",
        "Costo de la salsa",
        "Costo del queso",
        "Costo de la crema",
        "Costo de la lechuga",
        "Costo de empaque",
        "Costo final",
        "Precio de venta",
        "Utilidad bruta",
        "Margen bruto",
    ],
    "chilaquiles": [
        "Producto final",
        "Gramaje de totopos",
        "Costo de totopos",
        "Gramaje de pechuga/pollo preparado",
        "Costo de pechuga/pollo preparado",
        "Costo de telera (Solo para torta)",
        "Gramaje de la salsa",
        "Costo de la salsa",
        "Gramaje del queso",
        "Costo del queso",
        "Costo de empaque",
        "Costo final",
        "Precio de venta",
        "Utilidad bruta",
        "Margen bruto",
    ],
    "aguas": [
        "Producto final",
        "Costo de agua preparada",
        "Costo de empaque",
        "Costo final",
        "Precio de venta",
        "Utilidad bruta",
        "Margen bruto",
    ],
    "bolis": [
        "Producto final",
        "Costo de preparado",
        "Costo de empaque",
        "Costo final",
        "Precio de venta",
        "Utilidad bruta",
        "Margen bruto",
    ],
    "birria": [
        "Producto final",
        "Gramaje de carne",
        "Costo de carne",
        "Gramaje de queso",
        "Costo de queso",
        "Costos limon y salsa",
        "Costo de empaque",
        "Costo de tortilla",
        "Costo final",
        "Precio de venta",
        "Utilidad bruta",
        "Margen bruto",
    ],
}

def costing_menu_prices():
    return {
        normalize_kyte_text(product["nombre"]): float(product["precio"])
        for product in load_products(include_inactive=True)
    }

def costing_suggested_sale_price(product, menu_prices):
    normalized = normalize_kyte_text(product)
    candidates = [normalized]
    if normalized.startswith("flauta de "):
        candidates.append("flauta")
    elif normalized.startswith("agua de "):
        candidates.append("agua")
    elif normalized.startswith("boli de "):
        candidates.append("bolis")
    for candidate in candidates:
        if candidate in menu_prices:
            return menu_prices[candidate]
    return 0.0

def costing_component(table, product, ingredient):
    normalized = normalize_kyte_text(ingredient)
    normalized_product = normalize_kyte_text(product)
    if any(word in normalized for word in ["empaque", "vaso", "tapa", "bolsa", "servilleta"]):
        return "empaque"
    if table in ("aguas", "bolis"):
        return "preparado"
    if table == "chilaquiles":
        if "totopo" in normalized:
            return "totopos"
        if any(word in normalized for word in ["telera", "bolillo"]):
            return "telera"
        if "queso" in normalized:
            return "queso"
        if any(word in normalized for word in ["salsa", "jitomate", "tomate", "chile"]):
            return "salsa"
        if any(word in normalized for word in ["pollo", "pechuga"]):
            return "pollo"
        return "pollo"
    if table == "birria":
        if "queso" in normalized:
            return "queso"
        if "tortilla" in normalized:
            return "tortilla"
        if any(word in normalized for word in ["limon", "salsa"]):
            return "salsa"
        return "carne"
    if any(word in normalized for word in ["aceite", "manteca"]):
        return "freir"
    if any(word in normalized for word in ["lechuga"]):
        return "lechuga"
    if any(word in normalized for word in ["crema"]):
        return "crema"
    if "queso" in normalized:
        if "queso" in normalized_product:
            return "relleno"
        return "queso"
    if "tortilla" in normalized:
        return "tortilla"
    if any(word in normalized for word in ["salsa", "frijol", "limon"]):
        return "salsa"
    return "relleno"

def costing_component_quantity(quantity, unit, component):
    normalized_unit = normalize_kyte_text(unit)
    if component in ("relleno", "totopos", "pollo", "carne", "queso"):
        if normalized_unit in ("kg", "kilo", "kilos", "kilogramo", "kilogramos"):
            return quantity * 1000
    if component == "salsa" and normalized_unit in (
        "l", "lt", "litro", "litros", "mililitro", "mililitros"
    ):
        if normalized_unit in ("l", "lt", "litro", "litros"):
            return quantity * 1000
    return quantity

def costing_final_table_row(table, product, record, suggested_price):
    columns = COSTING_FINAL_TABLE_COLUMNS[table]
    row = {column: None for column in columns}
    row["Producto final"] = product
    price = suggested_price
    if record is None:
        row["Precio de venta"] = price if price > 0 else None
        return row

    raw_ingredients = record.get("ingredientes_json")
    ingredients = (
        json.loads(raw_ingredients)
        if raw_ingredients and pd.notna(raw_ingredients)
        else []
    )
    yield_amount = pd.to_numeric(record.get("rendimiento"), errors="coerce")
    if pd.isna(yield_amount) or yield_amount <= 0:
        yield_amount = 1.0
    component_costs = {}
    component_quantities = {}
    for ingredient in ingredients:
        component = costing_component(table, product, ingredient.get("ingrediente", ""))
        quantity = pd.to_numeric(ingredient.get("cantidad"), errors="coerce")
        line_cost = pd.to_numeric(ingredient.get("costo_total"), errors="coerce")
        if pd.isna(quantity):
            quantity = 0.0
        if pd.isna(line_cost):
            unit_cost = pd.to_numeric(ingredient.get("costo_unitario"), errors="coerce")
            line_cost = quantity * (0.0 if pd.isna(unit_cost) else unit_cost)
        component_costs[component] = component_costs.get(component, 0.0) + float(line_cost) / yield_amount
        component_quantities[component] = component_quantities.get(component, 0.0) + (
            costing_component_quantity(float(quantity), ingredient.get("unidad", ""), component)
            / yield_amount
        )

    cost = pd.to_numeric(record.get("costo_unitario"), errors="coerce")
    if pd.isna(cost):
        cost = sum(component_costs.values())
    stored_price = pd.to_numeric(record.get("precio_venta"), errors="coerce")
    if not pd.isna(stored_price) and stored_price > 0:
        price = float(stored_price)

    component_columns = {
        "flautas": {
            "tortilla": ("Costo de tortilla",),
            "relleno": ("Gramaje del relleno", "Costo de relleno"),
            "freir": ("Costo de freir",),
            "salsa": ("Gramaje de la salsa", "Costo de la salsa"),
            "queso": ("Costo del queso",),
            "crema": ("Costo de la crema",),
            "lechuga": ("Costo de la lechuga",),
            "empaque": ("Costo de empaque",),
        },
        "chilaquiles": {
            "totopos": ("Gramaje de totopos", "Costo de totopos"),
            "pollo": ("Gramaje de pechuga/pollo preparado", "Costo de pechuga/pollo preparado"),
            "telera": ("Costo de telera (Solo para torta)",),
            "salsa": ("Gramaje de la salsa", "Costo de la salsa"),
            "queso": ("Gramaje del queso", "Costo del queso"),
            "empaque": ("Costo de empaque",),
        },
        "aguas": {
            "preparado": ("Costo de agua preparada",),
            "empaque": ("Costo de empaque",),
        },
        "bolis": {
            "preparado": ("Costo de preparado",),
            "empaque": ("Costo de empaque",),
        },
        "birria": {
            "carne": ("Gramaje de carne", "Costo de carne"),
            "queso": ("Gramaje de queso", "Costo de queso"),
            "salsa": ("Costos limon y salsa",),
            "empaque": ("Costo de empaque",),
            "tortilla": ("Costo de tortilla",),
        },
    }
    for component, component_column_names in component_columns[table].items():
        cost_column = component_column_names[-1]
        if len(component_column_names) == 2:
            quantity_column = component_column_names[0]
            row[quantity_column] = component_quantities.get(component, 0.0)
        row[cost_column] = component_costs.get(component, 0.0)
    row["Costo final"] = float(cost)
    row["Precio de venta"] = price if price > 0 else None
    if price > 0:
        row["Utilidad bruta"] = price - float(cost)
        row["Margen bruto"] = (price - float(cost)) / price
    return row

def render_costing_final_table(category, config, history, menu_prices):
    category_history = history[
        history["tipo"].astype(str).eq("producto_final")
        & history["categoria"].astype(str).eq(category)
    ]
    existing_names = category_history["producto"].dropna().astype(str).tolist()
    products = list(dict.fromkeys(config["products"] + existing_names))
    table = config["table"]
    rows = []
    for product in products:
        record = latest_recipe_cost_record(
            history, "producto_final", category, product
        )
        rows.append(costing_final_table_row(
            table,
            product,
            record,
            costing_suggested_sale_price(product, menu_prices),
        ))
    money_columns = {
        column: st.column_config.NumberColumn(column, format="$%.2f")
        for column in COSTING_FINAL_TABLE_COLUMNS[table]
        if column.startswith("Costo")
        or column.startswith("Costos")
        or column in ("Precio de venta", "Utilidad bruta")
    }
    quantity_columns = {
        column: st.column_config.NumberColumn(column, format="%.1f")
        for column in COSTING_FINAL_TABLE_COLUMNS[table]
        if column.startswith("Gramaje")
    }
    column_config = {"Margen bruto": st.column_config.NumberColumn("Margen bruto", format="%.1%")}
    column_config.update(money_columns)
    column_config.update(quantity_columns)
    st.dataframe(
        pd.DataFrame(rows, columns=COSTING_FINAL_TABLE_COLUMNS[table]),
        width="stretch",
        hide_index=True,
        column_config=column_config,
    )

def get_recipe_cost_worksheet(tipo):
    worksheet_name = COSTING_WORKSHEET_NAMES[tipo]
    return get_named_gsheets_worksheet(
        COSTING_SHEET_URL,
        worksheet_name,
        RECIPE_COST_HISTORY_COLUMNS,
    )

@st.cache_data(ttl=60, show_spinner=False)
def read_recipe_cost_sheet(tipo):
    worksheet, error = get_recipe_cost_worksheet(tipo)
    if worksheet is None:
        return pd.DataFrame(columns=RECIPE_COST_HISTORY_COLUMNS), error
    try:
        records = worksheet.get_all_records()
    except Exception as error:
        return pd.DataFrame(columns=RECIPE_COST_HISTORY_COLUMNS), (
            f"No se pudo leer {worksheet.title} en Google Sheets: {error}"
        )
    history = pd.DataFrame(records)
    for column in RECIPE_COST_HISTORY_COLUMNS:
        if column not in history.columns:
            history[column] = ""
    history["tipo"] = tipo
    history["rendimiento"] = pd.to_numeric(history["rendimiento"], errors="coerce")
    history["costo_total"] = pd.to_numeric(history["costo_total"], errors="coerce")
    history["costo_unitario"] = pd.to_numeric(history["costo_unitario"], errors="coerce")
    history["precio_venta"] = pd.to_numeric(history["precio_venta"], errors="coerce")
    return history[RECIPE_COST_HISTORY_COLUMNS], None

def append_recipe_costs_to_sheet(tipo, snapshots):
    if not snapshots:
        return True, None
    worksheet, error = get_recipe_cost_worksheet(tipo)
    if worksheet is None:
        return False, error
    try:
        headers = [str(column).strip() for column in worksheet.row_values(1)]
        rows = [
            [snapshot.get(column, "") for column in headers]
            for snapshot in snapshots
        ]
        worksheet.append_rows(rows, value_input_option="RAW")
        return True, None
    except Exception as error:
        return False, f"No se pudo guardar el costeo en {worksheet.title}: {error}"

def append_recipe_cost_to_sheet(snapshot):
    synced, error = append_recipe_costs_to_sheet(
        snapshot["tipo"],
        [snapshot],
    )
    if synced:
        read_recipe_cost_sheet.clear()
    return synced, error

def normalize_recipe_cost_history(history):
    normalized = history.copy()
    for column in RECIPE_COST_HISTORY_COLUMNS:
        if column not in normalized.columns:
            normalized[column] = ""
    for column in ["rendimiento", "costo_total", "costo_unitario", "precio_venta"]:
        normalized[column] = pd.to_numeric(normalized[column], errors="coerce")
    return normalized[RECIPE_COST_HISTORY_COLUMNS]

def load_recipe_cost_history():
    if not RECIPE_COST_HISTORY_FILE.exists():
        local_history = pd.DataFrame(columns=RECIPE_COST_HISTORY_COLUMNS)
    else:
        local_history = normalize_recipe_cost_history(
            pd.read_csv(RECIPE_COST_HISTORY_FILE)
        )

    remote_histories = []
    errors = []
    sheets_changed = False
    for tipo in COSTING_WORKSHEET_NAMES:
        remote_history, error = read_recipe_cost_sheet(tipo)
        if error:
            errors.append(error)
            continue
        remote_histories.append(remote_history)
        remote_ids = set(
            remote_history["costeo_id"].fillna("").astype(str).str.strip()
        )
        pending_mask = (
            local_history["tipo"].astype(str).eq(tipo)
            & ~local_history["costeo_id"].fillna("").astype(str).str.strip().isin(remote_ids)
        )
        pending_snapshots = [
            pending.to_dict()
            for _, pending in local_history[pending_mask].iterrows()
        ]
        synced, sync_error = append_recipe_costs_to_sheet(tipo, pending_snapshots)
        if sync_error:
            errors.append(sync_error)
        elif pending_snapshots:
            sheets_changed = True

    combined = pd.concat(
        [local_history, *remote_histories],
        ignore_index=True,
        sort=False,
    )
    ids = combined["costeo_id"].fillna("").astype(str).str.strip()
    identified = combined[ids.ne("")].drop_duplicates(
        subset=["costeo_id"], keep="last"
    )
    unidentified = combined[ids.eq("")]
    combined = normalize_recipe_cost_history(pd.concat(
        [identified, unidentified],
        ignore_index=True,
        sort=False,
    ))
    if remote_histories:
        combined.to_csv(
            RECIPE_COST_HISTORY_FILE,
            index=False,
            encoding="utf-8-sig",
        )
    if sheets_changed:
        read_recipe_cost_sheet.clear()
    return combined, " ".join(dict.fromkeys(errors)) or None

def latest_recipe_cost_record(history, tipo, categoria, producto):
    matches = history[
        history["tipo"].astype(str).eq(tipo)
        & history["categoria"].astype(str).eq(categoria)
        & history["producto"].astype(str).eq(producto)
    ].copy()
    if matches.empty:
        return None
    matches["_fecha_orden"] = pd.to_datetime(matches["fecha_registro"], errors="coerce")
    return matches.sort_values("_fecha_orden").iloc[-1].drop(labels="_fecha_orden").to_dict()

def latest_purchase_costs(purchases):
    if purchases.empty:
        return {}
    catalog = load_purchase_catalog(include_inactive=True)
    inactive_products = set(
        catalog.loc[~catalog["activo"], "producto"]
        .astype(str)
        .str.strip()
        .str.casefold()
    )
    ordered = purchases.copy()
    ordered["_fecha_compra_orden"] = pd.to_datetime(
        ordered["fecha_compra"].astype(str), errors="coerce"
    )
    if "fecha_hora_registro" in ordered.columns:
        ordered["_hora_registro_orden"] = pd.to_datetime(
            ordered["fecha_hora_registro"], errors="coerce"
        )
    else:
        ordered["_hora_registro_orden"] = pd.NaT
    ordered = ordered.sort_values(
        ["_fecha_compra_orden", "_hora_registro_orden"],
        na_position="first",
    )
    latest = {}
    for _, row in ordered.iterrows():
        name = str(row.get("producto", "")).strip()
        unit = str(row.get("unidad_medida", "")).strip()
        unit_cost = pd.to_numeric(row.get("costo_unitario"), errors="coerce")
        if (
            not name
            or name.casefold() in inactive_products
            or not unit
            or pd.isna(unit_cost)
            or unit_cost <= 0
        ):
            continue
        label = f"{name} — compra ({unit})"
        latest[label] = {
            "source_type": "compra",
            "source_name": name,
            "unit": unit,
            "unit_cost": float(unit_cost),
        }
    return latest

def costing_ingredient_options(purchases, history, include_preparations=False):
    options = latest_purchase_costs(purchases)
    if include_preparations:
        preparation_records = history[
            history["tipo"].astype(str).eq("receta")
        ]
        for name in RECIPES_TO_COST:
            record = latest_recipe_cost_record(
                preparation_records, "receta", "Preparados", name
            )
            if record is None:
                continue
            unit_cost = pd.to_numeric(record.get("costo_unitario"), errors="coerce")
            unit = str(record.get("unidad_rendimiento", "")).strip()
            if pd.isna(unit_cost) or unit_cost <= 0 or not unit:
                continue
            label = f"{name} — preparado ({unit})"
            options[label] = {
                "source_type": "receta",
                "source_name": name,
                "unit": unit,
                "unit_cost": float(unit_cost),
            }
    return options

def calculate_recipe_cost(ingredient_rows, ingredient_options):
    ingredients = []
    errors = []
    for _, row in ingredient_rows.iterrows():
        raw_label = row.get("Ingrediente", "")
        label = "" if pd.isna(raw_label) else str(raw_label).strip()
        raw_quantity = row.get("Cantidad")
        quantity = pd.to_numeric(raw_quantity, errors="coerce")
        if not label and (pd.isna(quantity) or quantity == 0):
            continue
        if label not in ingredient_options:
            errors.append("Selecciona un ingrediente disponible para cada renglón capturado.")
            continue
        if pd.isna(quantity) or quantity <= 0:
            errors.append(f"Indica una cantidad mayor que cero para {label}.")
            continue
        option = ingredient_options[label]
        line_cost = float(quantity) * option["unit_cost"]
        ingredients.append({
            "origen": option["source_type"],
            "ingrediente": option["source_name"],
            "cantidad": float(quantity),
            "unidad": option["unit"],
            "costo_unitario": option["unit_cost"],
            "costo_total": line_cost,
        })
    if not ingredients:
        errors.append("Añade al menos un ingrediente con cantidad.")
    return ingredients, sum(item["costo_total"] for item in ingredients), errors

def save_recipe_cost_snapshot(
    tipo,
    categoria,
    producto,
    rendimiento,
    unidad_rendimiento,
    ingredientes,
    costo_total,
    history,
    precio_venta=0.0,
):
    if rendimiento <= 0:
        raise ValueError("El rendimiento debe ser mayor que cero.")
    if not ingredientes:
        raise ValueError("Añade al menos un ingrediente.")
    now = now_cdmx()
    snapshot = {
        "costeo_id": f"CST-{now.strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:4].upper()}",
        "tipo": tipo,
        "categoria": categoria,
        "producto": producto.strip(),
        "fecha_registro": now.strftime("%Y-%m-%d %H:%M:%S"),
        "rendimiento": float(rendimiento),
        "unidad_rendimiento": unidad_rendimiento,
        "costo_total": round(float(costo_total), 6),
        "costo_unitario": round(float(costo_total) / float(rendimiento), 6),
        "precio_venta": round(float(precio_venta), 2),
        "ingredientes_json": json.dumps(ingredientes, ensure_ascii=False),
    }
    history = pd.concat([history, pd.DataFrame([snapshot])], ignore_index=True)
    history[RECIPE_COST_HISTORY_COLUMNS].to_csv(
        RECIPE_COST_HISTORY_FILE, index=False, encoding="utf-8-sig"
    )
    _, sync_error = append_recipe_cost_to_sheet(snapshot)
    return snapshot, sync_error

@st.cache_data(ttl=60, show_spinner=False)
def load_purchase_analytics_data():
    local = load_purchases()
    try:
        config = load_gsheets_config()
    except ValueError as error:
        return local, f"No se pudo leer la configuración de Google Sheets: {error}"
    if not config.get("enabled") or not str(config.get("sheet_id_or_url", "")).strip():
        return local, None

    worksheet, error = get_gsheets_worksheet()
    if worksheet is None:
        return local, error
    try:
        sheet = pd.DataFrame(worksheet.get_all_records())
    except Exception as error:
        return local, f"No se pudieron leer las compras de Google Sheets: {error}"
    if sheet.empty:
        return local, None
    for column in PURCHASE_COLUMNS:
        if column not in sheet.columns:
            sheet[column] = ""
    sheet["compra_id"] = sheet["compra_id"].fillna("").astype(str).str.strip()
    local_ids = set(local["compra_id"].fillna("").astype(str).str.strip())
    sheet = sheet[
        sheet["compra_id"].eq("") | ~sheet["compra_id"].isin(local_ids)
    ].copy()
    category_by_product = purchase_category_map()
    sheet["categoria"] = sheet["categoria"].astype("object").fillna("").astype(str)
    blank_categories = sheet["categoria"].str.strip().eq("")
    sheet.loc[blank_categories, "categoria"] = sheet.loc[
        blank_categories, "producto"
    ].astype(str).str.strip().str.casefold().map(category_by_product)
    missing_categories = sheet["categoria"].isna() | sheet["categoria"].str.strip().eq("")
    sheet.loc[missing_categories, "categoria"] = sheet.loc[
        missing_categories, "producto"
    ].apply(infer_purchase_category)
    combined = pd.concat([local, sheet], ignore_index=True, sort=False)
    combined["fecha_compra"] = pd.to_datetime(
        combined["fecha_compra"], errors="coerce"
    ).dt.date
    combined["precio_total"] = pd.to_numeric(
        combined["precio_total"].astype(str)
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False),
        errors="coerce",
    ).fillna(0)
    return combined, None

def add_purchase(fecha_compra, proveedor, proveedor_detalle, forma_pago, producto, unidad_medida, cantidad, precio_total, colaborador, nota="", ticket_id="", turno=FIRST_SHIFT):
    df = load_purchases()
    cantidad_f = float(cantidad)
    precio_total_f = float(precio_total)
    if cantidad_f <= 0 or not cantidad_f.is_integer():
        raise ValueError("La cantidad de compra debe ser un entero mayor a cero.")
    if precio_total_f <= 0 or not precio_total_f.is_integer():
        raise ValueError("El costo total debe ser un entero mayor a cero.")
    turno = normalize_shift(turno)
    costo_unitario_f = round(precio_total_f / cantidad_f, 4) if cantidad_f > 0 else 0.0
    now = now_cdmx()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
    compra_id = f"CMP-{now.strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:4].upper()}"
    ticket_id = ticket_id or f"TCK-{now.strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:4].upper()}"

    row = {
        "compra_id": compra_id,
        "ticket_id": ticket_id,
        "fecha_compra": fecha_compra.strftime("%Y-%m-%d"),
        "turno": turno,
        "fecha_hora_registro": now_str,
        "proveedor": proveedor,
        "proveedor_detalle": proveedor_detalle.strip() if proveedor == "Otro" else proveedor,
        "forma_pago": forma_pago,
        "producto": producto.strip(),
        "categoria": purchase_category_for_product(producto),
        "unidad_medida": unidad_medida.strip(),
        "cantidad": cantidad_f,
        "precio_total": precio_total_f,
        "costo_unitario": costo_unitario_f,
        "colaborador": colaborador,
        "registrado_por": colaborador,
        "nota": nota.strip(),
        "sincronizado_gsheets": "No",
    }

    gs_ok, gs_msg = append_purchase_to_gsheets(row)
    if gs_ok:
        row["sincronizado_gsheets"] = "Si"

    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(PURCHASES_FILE, index=False, encoding="utf-8-sig")
    load_purchase_analytics_data.clear()
    return row, gs_ok, gs_msg

def update_purchase(compra_id, updates):
    df = load_purchases()
    for column in ["cantidad", "precio_total", "costo_unitario"]:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0).astype(float)
    for column in [
        "proveedor", "proveedor_detalle", "forma_pago", "producto",
        "unidad_medida", "colaborador", "registrado_por", "nota", "turno",
    ]:
        df[column] = df[column].astype("string").fillna("")
    matching = df["compra_id"].astype(str).str.strip() == str(compra_id).strip()
    if matching.sum() != 1:
        return False, f"No se encontró una compra única con el ID {compra_id}; no se hizo ningún cambio."

    editable_columns = {
        "fecha_compra", "proveedor", "proveedor_detalle", "forma_pago", "producto",
        "unidad_medida", "cantidad", "precio_total", "colaborador", "nota",
    }
    if not set(updates).issubset(editable_columns):
        return False, "La edición contiene campos que no están permitidos."
    row_index = df.index[matching][0]
    current = df.loc[row_index].to_dict()
    current.update(updates)

    proveedor = str(current["proveedor"]).strip()
    all_supplier_names = load_purchase_suppliers(include_inactive=True)["proveedor"].tolist()
    existing_proveedor = str(df.at[row_index, "proveedor"]).strip()
    if proveedor not in all_supplier_names + [OTRO_PROVEEDOR] and proveedor != existing_proveedor:
        return False, "Selecciona un proveedor válido."
    collaborator = str(current["colaborador"]).strip()
    existing_collaborator = str(df.at[row_index, "colaborador"]).strip()
    if collaborator not in load_team_members() and collaborator != existing_collaborator:
        return False, "Selecciona un colaborador válido."
    proveedor_detalle = str(current["proveedor_detalle"]).strip()
    if proveedor == "Otro" and not proveedor_detalle:
        return False, "Especifica el nombre del proveedor."
    current["proveedor_detalle"] = proveedor_detalle if proveedor == "Otro" else proveedor
    if not str(current["producto"]).strip() or not str(current["unidad_medida"]).strip():
        return False, "El producto y la unidad son obligatorios."
    if current["forma_pago"] not in ["Caja registradora", "Surtido"]:
        return False, "Selecciona un origen de pago válido."

    try:
        cantidad = float(current["cantidad"])
        precio_total = float(current["precio_total"])
    except (TypeError, ValueError):
        return False, "Cantidad y costo deben ser números enteros."
    if cantidad <= 0 or not cantidad.is_integer():
        return False, "La cantidad debe ser un entero mayor a cero."
    if precio_total <= 0 or not precio_total.is_integer():
        return False, "El costo total debe ser un entero mayor a cero."
    current["cantidad"] = cantidad
    current["precio_total"] = precio_total
    current["costo_unitario"] = round(precio_total / cantidad, 4)
    current["categoria"] = purchase_category_for_product(current["producto"])
    if isinstance(current["fecha_compra"], (date, datetime)):
        current["fecha_compra"] = current["fecha_compra"].strftime("%Y-%m-%d")
    else:
        parsed_date = pd.to_datetime(current["fecha_compra"], errors="coerce")
        if pd.isna(parsed_date):
            return False, "Selecciona una fecha válida."
        current["fecha_compra"] = parsed_date.strftime("%Y-%m-%d")

    current["turno"] = normalize_shift(current.get("turno"))
    changed_columns = {
        column: current[column]
        for column in set(updates) | {"proveedor_detalle", "costo_unitario", "categoria"}
        if column in current
    }
    changed_columns["fecha_compra"] = current["fecha_compra"]
    if str(current["sincronizado_gsheets"]).strip().lower() == "si":
        gs_ok, gs_msg = update_purchase_in_gsheets(compra_id, changed_columns)
        if not gs_ok:
            return False, gs_msg

    for column, value in changed_columns.items():
        df.at[row_index, column] = value
    df.to_csv(PURCHASES_FILE, index=False, encoding="utf-8-sig")
    load_purchase_analytics_data.clear()
    return True, "Compra actualizada en el historial y en Google Sheets cuando estaba sincronizada."

def delete_purchase(compra_id):
    df = load_purchases()
    matching = df["compra_id"].astype(str).str.strip() == str(compra_id).strip()
    if matching.sum() != 1:
        return False, f"No se encontró una compra única con el ID {compra_id}; no se hizo ningún cambio."

    purchase = df.loc[matching].iloc[0]
    already_synced = str(purchase["sincronizado_gsheets"]).strip().lower() == "si"
    if already_synced:
        should_check_sheet = True
    else:
        try:
            config = load_gsheets_config()
        except ValueError as error:
            return False, f"No se pudo validar la configuración de Google Sheets: {error}"
        should_check_sheet = bool(config.get("enabled")) and bool(
            str(config.get("sheet_id_or_url", "")).strip()
        )
    if should_check_sheet:
        gs_ok, gs_msg = delete_purchase_from_gsheets(compra_id)
        if not gs_ok:
            return False, gs_msg

    df = df.loc[~matching].copy()
    df.to_csv(PURCHASES_FILE, index=False, encoding="utf-8-sig")
    load_purchase_analytics_data.clear()
    return True, "Compra eliminada del historial local y de Google Sheets si se encontraba ahí."

def apply_purchase_table_changes(df_original, changes):
    added_rows = changes.get("added_rows", [])
    if added_rows:
        return False, "No se pueden añadir compras desde esta tabla; usa la pestaña Registrar compra."

    deleted_rows = {int(row_index) for row_index in changes.get("deleted_rows", [])}
    edited_rows = changes.get("edited_rows", {})
    completed = []
    errors = []

    for row_index, updates in edited_rows.items():
        row_index = int(row_index)
        if row_index in deleted_rows or not updates:
            continue
        if row_index < 0 or row_index >= len(df_original):
            errors.append(f"No se encontró el renglón editado {row_index + 1}.")
            continue
        compra_id = df_original.iloc[row_index]["compra_id"]
        ok, message = update_purchase(compra_id, updates)
        if ok:
            completed.append(f"actualizada {compra_id}")
        else:
            errors.append(f"{compra_id}: {message}")

    for row_index in sorted(deleted_rows, reverse=True):
        if row_index < 0 or row_index >= len(df_original):
            errors.append(f"No se encontró el renglón por eliminar {row_index + 1}.")
            continue
        compra_id = df_original.iloc[row_index]["compra_id"]
        ok, message = delete_purchase(compra_id)
        if ok:
            completed.append(f"eliminada {compra_id}")
        else:
            errors.append(f"{compra_id}: {message}")

    if errors:
        return False, " ".join(errors + (["Cambios aplicados: " + ", ".join(completed)] if completed else []))
    if not completed:
        return True, "No hay cambios pendientes en la tabla."
    return True, "Cambios guardados: " + ", ".join(completed) + "."

def get_order_items_for_edit(pedido_id):
    df = load_orders(include_cancelled=True)
    if df.empty:
        return pd.DataFrame()
    return df[df["pedido_id"].astype(str) == str(pedido_id)].copy()



def render_generic_product_modifiers(product):
    """Render configurable variants for any product type not handled by special logic."""
    modifiers = {}
    variant_df = load_product_variants(product.get("producto_id", ""))
    if variant_df.empty:
        return modifiers

    for _, row in variant_df.iterrows():
        group_name = str(row.get("group_name", "")).strip()
        group_type = str(row.get("group_type", "single")).strip()
        options_raw = str(row.get("options", "")).strip()
        options = [x.strip() for x in options_raw.split(",") if x.strip()]

        if not group_name or not options:
            continue

        if group_type == "multi":
            modifiers[group_name] = st.multiselect(group_name, options, key=f"mod_{product.get('producto_id')}_{group_name}")
        else:
            modifiers[group_name] = st.selectbox(group_name, options, key=f"mod_{product.get('producto_id')}_{group_name}")

    return modifiers


# =========================
# DIALOGOS
# =========================

@st.dialog("Opciones del producto")
def open_modifier_dialog(product_name):
    product = get_product(product_name)
    st.markdown(f'<div class="modal-title">{product["nombre"]}</div>', unsafe_allow_html=True)

    if product["tipo"] != "pedido_flautas":
        st.markdown(f'<div class="modal-price">{money(product["precio"])}</div>', unsafe_allow_html=True)

    quantity = 1
    modifiers = {}
    unit_price = product["precio"]
    total_override = None

    if product["tipo"] == "combo":
        quantity = st.number_input("Cantidad", min_value=1, max_value=20, value=1, step=1)
        sabores_1 = get_variant_options(product.get("producto_id", "combo"), "Sabor 1", SABORES_FLAUTA)
        sabores_2 = get_variant_options(product.get("producto_id", "combo"), "Sabor 2", SABORES_FLAUTA)
        bebidas_combo = get_variant_options(product.get("producto_id", "combo"), "Bebida", BEBIDAS_COMBO)
        presentaciones = get_variant_options(product.get("producto_id", "combo"), "Presentacion", PRESENTACION)
        quitar_opts = get_variant_options(product.get("producto_id", "combo"), "Quitar", QUITAR_OPCIONES)
        salsa_opts = get_variant_options(product.get("producto_id", "combo"), "Salsa", SALSAS)
        st.subheader("Sabores de flautas")
        c1, c2 = st.columns(2)
        with c1:
            modifiers["Sabor 1"] = st.selectbox("Flauta 1", sabores_1)
        with c2:
            modifiers["Sabor 2"] = st.selectbox("Flauta 2", sabores_2)
        modifiers["Bebida"] = st.selectbox("Bebida del combo", bebidas_combo)
        modifiers["Presentacion"] = st.radio("Presentacion", presentaciones, horizontal=True)
        modifiers["Quitar"] = st.multiselect("Quitar opcional", quitar_opts)
        modifiers["Salsa"] = st.radio("Salsa", salsa_opts if salsa_opts else [""], horizontal=True)

    elif product["tipo"] == "flauta_individual":
        quantity = st.number_input("Cantidad", min_value=1, max_value=20, value=1, step=1)
        sabores = get_variant_options(product.get("producto_id", "flauta"), "Sabor", SABORES_FLAUTA)
        presentaciones = get_variant_options(product.get("producto_id", "flauta"), "Presentacion", PRESENTACION)
        quitar_opts = get_variant_options(product.get("producto_id", "flauta"), "Quitar", QUITAR_OPCIONES)
        salsa_opts = get_variant_options(product.get("producto_id", "flauta"), "Salsa", SALSAS)
        modifiers["Sabor"] = st.selectbox("Sabor", sabores)
        modifiers["Presentacion"] = st.radio("Presentacion", presentaciones, horizontal=True)
        modifiers["Quitar"] = st.multiselect("Quitar opcional", quitar_opts)
        modifiers["Salsa"] = st.radio("Salsa", salsa_opts if salsa_opts else [""], horizontal=True)

    elif product["tipo"] == "pedido_flautas":
        st.markdown('<div class="modal-price">$30 por flauta</div>', unsafe_allow_html=True)
        modifiers["Persona"] = st.text_input("Nombre o referencia de la persona", placeholder="Ej. Juan, Mesa 2, Cliente 1")
        st.caption("Usa esto cuando varias flautas deben ir en el mismo vaso o charola.")
        flauta_counts = {}
        st.subheader("Flautas en el mismo pedido")
        cols = st.columns(2)
        rellenos = get_variant_options(product.get("producto_id", "pedido_flautas"), "Rellenos", SABORES_FLAUTA)
        for i, sabor in enumerate(rellenos):
            with cols[i % 2]:
                qty_sabor = st.number_input(sabor, min_value=0, max_value=20, value=0, step=1, key=f"pedido_flautas_{sabor}")
                if qty_sabor > 0:
                    flauta_counts[sabor] = int(qty_sabor)
        total_flautas = sum(flauta_counts.values())
        quantity = total_flautas
        unit_price = 30
        total_override = total_flautas * 30
        modifiers["Flautas Cantidades"] = flauta_counts
        modifiers["Flautas"] = ", ".join([f"{sabor}: {qty}" for sabor, qty in flauta_counts.items()])
        presentaciones = get_variant_options(product.get("producto_id", "pedido_flautas"), "Presentacion", PRESENTACION)
        quitar_opts = get_variant_options(product.get("producto_id", "pedido_flautas"), "Quitar", QUITAR_OPCIONES)
        salsa_opts = get_variant_options(product.get("producto_id", "pedido_flautas"), "Salsa", SALSAS)
        modifiers["Presentacion"] = st.radio("Presentacion", presentaciones, horizontal=True)
        modifiers["Quitar"] = st.multiselect("Quitar opcional", quitar_opts)
        modifiers["Salsa"] = st.radio("Salsa", salsa_opts if salsa_opts else [""], horizontal=True)
        st.info(f"Total flautas: {total_flautas} | Total: {money(total_override)}")

    elif product["tipo"] == "agua":
        quantity = st.number_input("Cantidad", min_value=1, max_value=20, value=1, step=1)
        modifiers["Sabor"] = st.selectbox("Sabor de agua", get_variant_options(product.get("producto_id", "agua"), "Sabor", SABORES_AGUA))

    elif product["tipo"] == "refresco":
        quantity = st.number_input("Cantidad", min_value=1, max_value=20, value=1, step=1)
        refresco_options = get_variant_options(product.get("producto_id", "refresco"), "Sabor", list(REFRESCOS.keys()))
        sabor_refresco = st.selectbox("Refresco", refresco_options)
        modifiers["Sabor"] = sabor_refresco
        unit_price = REFRESCOS.get(sabor_refresco, product["precio"])
        st.info(f"Precio de {sabor_refresco}: {money(unit_price)}")

    elif product["tipo"] == "bolis":
        quantity = st.number_input("Cantidad", min_value=1, max_value=20, value=1, step=1)
        modifiers["Sabor"] = st.selectbox("Sabor de boli", get_variant_options(product.get("producto_id", "bolis"), "Sabor", SABORES_BOLIS))

    else:
        quantity = st.number_input("Cantidad", min_value=1, max_value=20, value=1, step=1)
        modifiers.update(render_generic_product_modifiers(product))

    notes = st.text_input("Nota opcional", placeholder="Ej. poca salsa, entregar primero, etc.")

    c_add, c_cancel = st.columns(2)
    with c_add:
        disabled = product["tipo"] == "pedido_flautas" and quantity == 0
        if st.button("Agregar al pedido", width="stretch", type="primary", disabled=disabled):
            add_to_cart(product, modifiers=modifiers, quantity=quantity, notes=notes, unit_price=unit_price, total_override=total_override)
            st.rerun()
    with c_cancel:
        if st.button("Cancelar", width="stretch"):
            st.rerun()


@st.dialog("Modificar pedido")
def open_edit_order_dialog(pedido_id, empleado):
    df = load_orders(include_cancelled=True)
    if df.empty:
        st.info("No hay datos.")
        return

    mask = df["pedido_id"].astype(str) == str(pedido_id)
    detail = df[mask].copy()
    if detail.empty:
        st.warning("No encontre ese pedido.")
        return

    first = detail.iloc[0]
    st.subheader(f"Pedido #{pedido_id}")
    st.caption("Esta edicion modifica datos generales del pedido. Para cambiar productos, cancela el pedido y vuelve a capturarlo correctamente.")

    cliente = st.text_input("Cliente / referencia", value=str(first.get("cliente", "")))
    tipo_pedido = st.selectbox(
        "Tipo de pedido",
        ["Para llevar", "Comer aqui"],
        index=0 if str(first.get("tipo_pedido", "Para llevar")) == "Para llevar" else 1
    )
    metodo_actual = str(first.get("metodo_pago", "Efectivo"))
    metodos = ["Efectivo", "Transferencia", "Tarjeta"]
    metodo_pago = st.selectbox("Metodo de pago", metodos, index=metodos.index(metodo_actual) if metodo_actual in metodos else 0)

    estado_actual = str(first.get("estado", "Pendiente"))
    estado = st.selectbox("Estado", ESTADOS_PEDIDO, index=ESTADOS_PEDIDO.index(estado_actual) if estado_actual in ESTADOS_PEDIDO else 0)

    st.write("Detalle actual:")
    st.dataframe(detail[["producto", "cantidad", "precio_unitario", "total_producto", "modificadores", "notas"]], width="stretch", hide_index=True)

    st.divider()
    st.subheader("Cancelar pedido")
    motivo_cancelacion = st.text_input("Motivo de cancelacion")
    admin_password = ""
    if empleado == "Admin":
        admin_password = st.text_input("Contraseña admin para cancelar", type="password")

    c1, c2, c3 = st.columns(3)

    with c1:
        if st.button("Guardar cambios", width="stretch", type="primary"):
            df.loc[mask, "cliente"] = cliente
            df.loc[mask, "tipo_pedido"] = tipo_pedido
            df.loc[mask, "metodo_pago"] = metodo_pago
            df.loc[mask, "estado"] = estado
            if estado == "Cancelado":
                df.loc[mask, "cancelado"] = "Si"
                df.loc[mask, "cancelado_por"] = empleado
                df.loc[mask, "fecha_cancelacion"] = now_cdmx().strftime("%Y-%m-%d %H:%M:%S")
            save_orders_df(df)
            st.success("Pedido actualizado.")
            st.rerun()

    with c2:
        if st.button("Cancelar pedido", width="stretch"):
            if empleado == "Admin" and admin_password != ADMIN_CANCEL_PASSWORD:
                st.error("Contraseña incorrecta.")
            elif not motivo_cancelacion.strip():
                st.warning("Escribe el motivo de cancelacion.")
            else:
                df.loc[mask, "estado"] = "Cancelado"
                df.loc[mask, "cancelado"] = "Si"
                df.loc[mask, "motivo_cancelacion"] = motivo_cancelacion
                df.loc[mask, "cancelado_por"] = empleado
                df.loc[mask, "fecha_cancelacion"] = now_cdmx().strftime("%Y-%m-%d %H:%M:%S")
                save_orders_df(df)
                st.success("Pedido cancelado.")
                st.rerun()

    with c3:
        if st.button("Cerrar", width="stretch"):
            st.rerun()


@st.dialog("Detalle del pedido")
def open_order_detail(pedido_id):
    df = load_orders(include_cancelled=True)
    if df.empty:
        st.info("No hay datos.")
        return

    detail = df[df["pedido_id"].astype(str) == str(pedido_id)].copy()
    if detail.empty:
        st.warning("No encontre ese pedido.")
        return

    first = detail.iloc[0]
    st.subheader(f"Pedido #{pedido_id}")
    st.write(f"**Hora:** {first['fecha_hora'].strftime('%H:%M:%S') if pd.notna(first['fecha_hora']) else ''}")
    st.write(f"**Estado:** {first['estado']}")
    st.write(f"**Pago:** {first['metodo_pago']}")
    st.write(f"**Tipo:** {first['tipo_pedido']}")
    st.write(f"**Cliente:** {first['cliente']}")
    st.write(f"**Colaborador:** {first['empleado']}")
    st.write(f"**Total:** {money(detail['total_pedido'].max())}")
    if str(first.get("cancelado", "No")) == "Si":
        st.error(f"Cancelado. Motivo: {first.get('motivo_cancelacion', '')}")

    cols_to_show = ["producto", "cantidad", "precio_unitario", "total_producto", "modificadores", "notas"]
    st.dataframe(detail[cols_to_show], width="stretch")

# =========================
# VISTA POS
# =========================

def render_fidelity(empleado):
    st.markdown('<div class="section-title">Fidelización de clientes</div>', unsafe_allow_html=True)
    st.caption("Registra una visita por teléfono. El nombre es opcional; usa el mismo número para consultar el historial.")

    visits, sheet_error = load_fidelity_visits()
    if sheet_error:
        st.warning(f"Google Sheets no está disponible; se muestran los registros locales. {sheet_error}")
    pending_count = int(
        (visits["sincronizado_gsheets"].astype(str).str.strip().str.casefold() != "si").sum()
    ) if not visits.empty else 0
    if pending_count:
        if st.button(f"Sincronizar {pending_count} visitas pendientes"):
            ok, message = sync_pending_fidelity_visits()
            (st.success if ok else st.error)(message)
            visits, sheet_error = load_fidelity_visits()

    with st.form("customer_fidelity_form"):
        phone_value = st.text_input("Número de teléfono", placeholder="Ej. 5512345678")
        name_value = st.text_input("Nombre (opcional)", placeholder="Nombre del cliente")
        consult_clicked, register_clicked = st.columns(2)
        with consult_clicked:
            consult_submitted = st.form_submit_button("Consultar cliente")
        with register_clicked:
            register_submitted = st.form_submit_button("Registrar visita", type="primary")

    normalized_phone = normalize_customer_phone(phone_value)
    if consult_submitted or register_submitted:
        if not 10 <= len(normalized_phone) <= 15:
            st.error("Captura un teléfono con entre 10 y 15 dígitos.")
            return
        if register_submitted:
            if len(str(name_value).strip()) > 100:
                st.error("El nombre no puede tener más de 100 caracteres.")
                return
            ok, message = save_customer_visit(normalized_phone, name_value, empleado)
            (st.success if ok else st.warning)(message)
            visits, sheet_error = load_fidelity_visits()
            if sheet_error:
                st.warning(f"Google Sheets no está disponible; se muestran los registros locales. {sheet_error}")

        customer_visits = visits[visits["telefono"] == normalized_phone].copy()
        if customer_visits.empty:
            st.info("No hay visitas anteriores con este número. Al registrar, comenzará su historial de cliente.")
            return

        customer_visits = customer_visits.sort_values(["fecha", "fecha_hora"])
        latest_name = customer_visits.loc[
            customer_visits["nombre"].astype(str).str.strip().ne(""),
            "nombre",
        ]
        customer_name = latest_name.iloc[-1] if not latest_name.empty else ""
        if customer_name:
            st.subheader(customer_name)
        current_date = today_cdmx()
        week_start = current_date - timedelta(days=current_date.weekday())
        month_start = current_date.replace(day=1)
        visit_dates = customer_visits["fecha"]
        week_visits = int(visit_dates.map(lambda value: week_start <= value <= current_date).sum())
        month_visits = int(visit_dates.map(lambda value: month_start <= value <= current_date).sum())
        first_visit = min(visit_dates)
        metrics = st.columns(3)
        metrics[0].metric("Visitas esta semana", week_visits)
        metrics[1].metric("Visitas este mes", month_visits)
        metrics[2].metric("Cliente desde", first_visit.strftime("%d/%m/%Y"))
        st.caption(f"Visitas registradas en total: {len(customer_visits)}")

    elif visits.empty:
        st.info("Aún no hay visitas registradas.")

def render_pos(empleado):
    st.markdown("""
    <div class="topbar">
        <div class="menu-icon">☰</div>
        <div class="checkout-title">Ventas / POS</div>
    </div>
    """, unsafe_allow_html=True)

    main_col, cart_col = st.columns([2.25, 1], gap="large")

    with main_col:
        categorias = get_categories()
        cat_cols = st.columns(len(categorias))
        for i, cat in enumerate(categorias):
            with cat_cols[i]:
                if st.button(cat, width="stretch", type="primary" if st.session_state.selected_category == cat else "secondary"):
                    st.session_state.selected_category = cat
                    st.rerun()

        st.divider()

        productos_disponibles = load_products(include_inactive=False)
        filtered = productos_disponibles if st.session_state.selected_category == "ALL" else [p for p in productos_disponibles if p["categoria"] == st.session_state.selected_category]

        cols_per_row = 3
        for i in range(0, len(filtered), cols_per_row):
            cols = st.columns(cols_per_row)
            for j, product in enumerate(filtered[i:i + cols_per_row]):
                with cols[j]:
                    price_label = f"Starting {money(product['precio'])}" if product.get("precio_variable") else money(product["precio"])
                    if product["tipo"] == "pedido_flautas":
                        price_label = "$30 c/u"
                    image_part = f'<img src="{product.get("image_url","")}" style="max-width:100%; max-height:100%; object-fit:contain;" />' if str(product.get("image_url","")).strip() else product['icono']
                    st.markdown(f"""
                        <div class="product-card">
                            <div class="product-image">{image_part}</div>
                            <div class="product-footer">
                                <div class="product-name">{product['nombre']}</div>
                                <div class="product-price">{price_label}</div>
                            </div>
                        </div>
                    """, unsafe_allow_html=True)

                    if st.button("Agregar", key=f"add_{product['nombre']}", width="stretch"):
                        has_configured_variants = get_variant_count(product.get("producto_id", "")) > 0
                        if product["requiere_modificador"] or has_configured_variants:
                            open_modifier_dialog(product["nombre"])
                        else:
                            add_to_cart(product)
                            st.toast(f"{product['nombre']} agregado")
                            st.rerun()

    with cart_col:
        with st.container(border=True):
            st.markdown('<div class="cart-title">Pedido actual</div>', unsafe_allow_html=True)
            st.caption(f"Colaborador: {empleado}")

            if not st.session_state.cart:
                st.info("No item")
            else:
                for idx, item in enumerate(st.session_state.cart):
                    st.markdown('<div class="cart-item">', unsafe_allow_html=True)
                    st.markdown(f'<div class="cart-item-title">{item["cantidad"]} x {item["producto"]} — {money(item["total"])}</div>', unsafe_allow_html=True)
                    mod_text = summarize_modifiers(item["modificadores"])
                    if mod_text:
                        st.markdown(f'<div class="cart-item-detail">{mod_text}</div>', unsafe_allow_html=True)
                    if item["notas"]:
                        st.markdown(f'<div class="cart-item-detail">Nota: {item["notas"]}</div>', unsafe_allow_html=True)

                    if item["tipo"] == "pedido_flautas":
                        if st.button("Quitar", key=f"remove_{item['id']}", width="stretch"):
                            st.session_state.cart.pop(idx)
                            st.rerun()
                    else:
                        del_col, qty_col = st.columns([1, 1])
                        with del_col:
                            if st.button("Quitar", key=f"remove_{item['id']}", width="stretch"):
                                st.session_state.cart.pop(idx)
                                st.rerun()
                        with qty_col:
                            if st.button("+1", key=f"plus_{item['id']}", width="stretch"):
                                item["cantidad"] += 1
                                item["total"] = item["cantidad"] * item["precio_unitario"]
                                st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)

            st.markdown(f'<div class="cart-total">{money(get_cart_total())}<br><span style="font-size:0.95rem;">{len(st.session_state.cart)} items</span></div>', unsafe_allow_html=True)

            st.divider()
            customer_name = st.text_input("Cliente / referencia", placeholder="Mesa 1, Juan, para llevar")
            order_type = st.radio("Tipo", ["Para llevar", "Comer aqui"], horizontal=True)
            payment_method = st.radio("Pago", ["Efectivo", "Transferencia", "Tarjeta"], horizontal=True)

            if st.button("Continuar venta", width="stretch", type="primary", disabled=not st.session_state.cart):
                order_id = st.session_state.order_counter
                total = get_cart_total()
                ticket_cliente = build_ticket_cliente(order_id, customer_name, payment_method, order_type, st.session_state.cart, total, empleado)
                ticket_cocina = build_ticket_cocina(order_id, customer_name, order_type, st.session_state.cart)
                save_order(order_id, customer_name, payment_method, order_type, st.session_state.cart, total, empleado)
                st.session_state.last_ticket_cliente = ticket_cliente
                st.session_state.last_ticket_cocina = ticket_cocina
                st.session_state.cart = []
                st.session_state.order_counter += 1
                st.success(f"Pedido #{order_id} guardado")

            if st.button("Vaciar pedido", width="stretch", disabled=not st.session_state.cart):
                st.session_state.cart = []
                st.rerun()

    with st.expander("Ultimos tickets preparados"):
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Ticket cliente")
            if st.session_state.last_ticket_cliente:
                st.markdown(f'<div class="ticket-box">{st.session_state.last_ticket_cliente}</div>', unsafe_allow_html=True)
            else:
                st.info("Todavia no hay ticket.")
        with c2:
            st.subheader("Ticket cocina")
            if st.session_state.last_ticket_cocina:
                st.markdown(f'<div class="ticket-box">{st.session_state.last_ticket_cocina}</div>', unsafe_allow_html=True)
            else:
                st.info("Todavia no hay ticket.")

# =========================
# VENTAS KYTE: ANALYTICS Y PRODUCCION SUGERIDA
# =========================

def filter_kyte_by_dates(dataframe, start_date, end_date):
    if dataframe.empty:
        return dataframe.copy()
    return dataframe[
        (dataframe["fecha"] >= start_date)
        & (dataframe["fecha"] <= end_date)
    ].copy()

def match_analytics_product(product_name, category, products):
    normalized_name = normalize_kyte_text(product_name)
    by_name = {
        normalize_kyte_text(product["nombre"]): product
        for product in products
    }
    if normalized_name in by_name:
        return by_name[normalized_name]

    product_id_by_category = {
        "flautas individuales": "flauta",
        "aguas": "agua",
        "refrescos": "refresco",
        "bolis": "bolis",
        "cafes": "cafe",
        "combos": "combo",
    }
    product_id = product_id_by_category.get(normalize_kyte_text(category))
    if product_id:
        return next(
            (
                product for product in products
                if str(product.get("producto_id", "")).strip() == product_id
            ),
            None,
        )
    return None

def build_product_profit_report(period_sales, products):
    columns = [
        "Producto vendido",
        "Producto del diccionario",
        "Unidades vendidas",
        "Precio final al consumidor",
        "Costo de producción",
        "Utilidad unitaria",
        "Venta estimada",
        "Costo total estimado",
        "Utilidad total estimada",
        "Margen bruto",
    ]
    if period_sales.empty:
        return pd.DataFrame(columns=columns)

    sold_products = (
        period_sales.groupby(
            ["producto_final", "categoria"],
            as_index=False,
            dropna=False,
        )["cantidad"]
        .sum()
        .rename(columns={
            "producto_final": "Producto vendido",
            "categoria": "categoria",
            "cantidad": "Unidades vendidas",
        })
    )
    rows = []
    for _, sale in sold_products.iterrows():
        product = match_analytics_product(
            sale["Producto vendido"],
            sale["categoria"],
            products,
        )
        units = float(sale["Unidades vendidas"])
        price = (
            float(product.get("precio", 0))
            if product is not None
            else float("nan")
        )
        production_cost = (
            float(product.get("costo_produccion", price * 0.5))
            if product is not None
            else float("nan")
        )
        valid_price = pd.notna(price) and price > 0
        valid_cost = pd.notna(production_cost) and production_cost >= 0
        unit_profit = price - production_cost if valid_price and valid_cost else float("nan")
        estimated_sales = units * price if valid_price else float("nan")
        estimated_cost = units * production_cost if valid_price and valid_cost else float("nan")
        total_profit = units * unit_profit if valid_price and valid_cost else float("nan")
        rows.append({
            "Producto vendido": sale["Producto vendido"],
            "Producto del diccionario": (
                product["nombre"] if product is not None else "Sin configurar"
            ),
            "Unidades vendidas": units,
            "Precio final al consumidor": price,
            "Costo de producción": production_cost,
            "Utilidad unitaria": unit_profit,
            "Venta estimada": estimated_sales,
            "Costo total estimado": estimated_cost,
            "Utilidad total estimada": total_profit,
            "Margen bruto": unit_profit / price if valid_price and valid_cost else float("nan"),
        })
    return pd.DataFrame(rows, columns=columns)

def normalize_recipe_unit(unit):
    normalized = normalize_kyte_text(unit)
    if normalized in ("l", "lt", "litro", "litros"):
        return "L"
    if normalized in ("ml", "mililitro", "mililitros"):
        return "ml"
    if normalized in ("kg", "kilo", "kilos", "kilogramo", "kilogramos"):
        return "kg"
    if normalized in ("g", "gr", "gramo", "gramos"):
        return "g"
    return str(unit).strip()

def calculate_internal_prepared_demand(consumptions, start_date, end_date):
    columns = ["insumo_preparado", "cantidad", "unidad"]
    if consumptions.empty:
        return pd.DataFrame(columns=columns)

    prepared_units = {
        item["producto"]: item["unidad"]
        for item in PRODUCTION_ITEMS
    }
    rows = []
    for _, record in consumptions.iterrows():
        consumption_date = record.get("fecha")
        if not isinstance(consumption_date, date) or not start_date <= consumption_date <= end_date:
            continue
        prepared = str(record.get("insumo_preparado", "")).strip()
        target_unit = prepared_units.get(prepared)
        if target_unit not in ("kg", "litros"):
            continue
        quantity = pd.to_numeric(
            pd.Series([record.get("cantidad")]),
            errors="coerce",
        ).iloc[0]
        if pd.isna(quantity) or quantity <= 0:
            continue
        unit = normalize_recipe_unit(record.get("unidad", ""))
        if target_unit == "kg" and unit in ("g", "kg"):
            quantity = quantity / 1000 if unit == "g" else quantity
            unit = "kg"
        elif target_unit == "litros" and unit in ("ml", "L"):
            quantity = quantity / 1000 if unit == "ml" else quantity
            unit = "L"
        else:
            continue
        rows.append({
            "insumo_preparado": prepared,
            "cantidad": float(quantity),
            "unidad": unit,
        })
    if not rows:
        return pd.DataFrame(columns=columns)
    return (
        pd.DataFrame(rows)
        .groupby(["insumo_preparado", "unidad"], as_index=False)["cantidad"]
        .sum()
        .assign(cantidad=lambda frame: frame["cantidad"].round(3))
    )

def calculate_prepared_demand_detail(component_sales, recipes):
    columns = [
        "insumo_preparado",
        "producto_final",
        "unidades_vendidas",
        "cantidad",
        "unidad",
    ]
    missing_columns = ["producto_final", "unidades_vendidas", "motivo"]
    if component_sales.empty:
        return (
            pd.DataFrame(columns=columns),
            pd.DataFrame(columns=missing_columns),
        )

    product_counts = (
        component_sales.groupby("producto_final", dropna=False)["cantidad"]
        .sum()
        .reset_index()
        .rename(columns={"cantidad": "unidades_vendidas"})
    )
    recipe_products = set(recipes["producto_final"].astype(str))
    missing = product_counts[
        ~product_counts["producto_final"].astype(str).isin(recipe_products)
    ].copy()
    missing["motivo"] = "Sin receta"
    if recipes.empty:
        return pd.DataFrame(columns=columns), missing

    prepared_units = {
        item["producto"]: item["unidad"]
        for item in PRODUCTION_ITEMS
    }
    joined = product_counts.merge(recipes, on="producto_final", how="inner")
    demand_rows = []
    incompatible_products = set()
    for _, row in joined.iterrows():
        ingredient = str(row["insumo_preparado"]).strip()
        unit = normalize_recipe_unit(row["unidad_consumo"])
        quantity = float(row["unidades_vendidas"]) * float(row["cantidad_por_unidad"])
        target_unit = prepared_units.get(ingredient)
        if target_unit == "kg":
            if unit not in ("g", "kg"):
                incompatible_products.add(str(row["producto_final"]))
                continue
            quantity = quantity / 1000 if unit == "g" else quantity
            unit = "kg"
        elif target_unit == "litros":
            if unit not in ("ml", "L"):
                incompatible_products.add(str(row["producto_final"]))
                continue
            quantity = quantity / 1000 if unit == "ml" else quantity
            unit = "L"
        demand_rows.append({
            "insumo_preparado": ingredient,
            "producto_final": str(row["producto_final"]),
            "unidades_vendidas": float(row["unidades_vendidas"]),
            "cantidad": quantity,
            "unidad": unit,
        })

    if incompatible_products:
        demand_rows = [
            row for row in demand_rows
            if row["producto_final"] not in incompatible_products
        ]
        incompatible = product_counts[
            product_counts["producto_final"].astype(str).isin(incompatible_products)
        ].copy()
        incompatible["motivo"] = "Unidad no compatible con kg/litros del insumo"
        missing = pd.concat([missing, incompatible], ignore_index=True)

    detail = pd.DataFrame(demand_rows, columns=columns)
    if not detail.empty:
        detail = (
            detail.groupby(
                ["insumo_preparado", "producto_final", "unidad"],
                as_index=False,
            )
            .agg(
                unidades_vendidas=("unidades_vendidas", "max"),
                cantidad=("cantidad", "sum"),
            )
            .sort_values(["insumo_preparado", "producto_final"])
        )
    return detail, missing

def aggregate_prepared_demand(detail):
    columns = ["insumo_preparado", "cantidad", "unidad"]
    if detail.empty:
        return pd.DataFrame(columns=columns)
    demand = (
        detail.groupby(["insumo_preparado", "unidad"], as_index=False)["cantidad"]
        .sum()
        .sort_values("insumo_preparado")
    )
    demand["cantidad"] = demand["cantidad"].round(3)
    return demand

def calculate_prepared_demand(component_sales, recipes):
    detail, missing = calculate_prepared_demand_detail(component_sales, recipes)
    return aggregate_prepared_demand(detail), missing

PREPARED_PURCHASE_INGREDIENTS = {
    "Pollo preparado": [
        ("Pollo", ("pollo",)),
    ],
    "Birria": [
        ("Carne de res", ("carne de res", "res")),
    ],
    "Tinga": [
        ("Carne de cerdo/puerco", ("carne de cerdo", "carne de puerco", "cerdo", "puerco")),
    ],
    "Papa con chorizo": [
        ("Papa", ("papa",)),
        ("Chorizo", ("chorizo",)),
    ],
    "Cochinita pibil": [
        ("Carne de cerdo/puerco", ("carne de cerdo", "carne de puerco", "cerdo", "puerco")),
    ],
}

def format_short_spanish_date(value):
    month = (
        "ene", "feb", "mar", "abr", "may", "jun",
        "jul", "ago", "sep", "oct", "nov", "dic",
    )[value.month - 1]
    return f"{value.day} {month}"

def build_weekly_purchase_activity(week_start, production, purchases):
    week_end = week_start + timedelta(days=6)
    if purchases.empty:
        week_purchases = pd.DataFrame(columns=PURCHASE_COLUMNS)
    else:
        week_purchases = purchases.copy()
        if "fecha_compra" not in week_purchases.columns:
            week_purchases["fecha_compra"] = pd.NaT
        week_purchases["fecha_compra"] = pd.to_datetime(
            week_purchases["fecha_compra"],
            errors="coerce",
        ).dt.date
        week_purchases["cantidad"] = pd.to_numeric(
            week_purchases.get("cantidad", 0),
            errors="coerce",
        )
        week_purchases = week_purchases[
            week_purchases["fecha_compra"].apply(
                lambda value: isinstance(value, date)
                and week_start <= value <= week_end
            )
        ].copy()

    rows = []
    for item in PRODUCTION_ITEMS:
        prepared = item["producto"]
        production_column = production_column_for_item(item)
        produced_dates = set()
        if not production.empty and production_column in production.columns:
            for _, production_row in production.iterrows():
                produced_date = production_row.get("fecha")
                if not isinstance(produced_date, date) or not week_start <= produced_date <= week_end:
                    continue
                quantity = pd.to_numeric(
                    pd.Series([production_row.get(production_column)]),
                    errors="coerce",
                ).iloc[0]
                if pd.notna(quantity) and quantity > 0:
                    produced_dates.add(produced_date)

        ingredient_groups = PREPARED_PURCHASE_INGREDIENTS.get(prepared)
        purchase_details = []
        purchased_dates = set()
        if ingredient_groups:
            if not week_purchases.empty:
                for ingredient_label, aliases in ingredient_groups:
                    ingredient_rows = []
                    for _, purchase_row in week_purchases.iterrows():
                        raw_product_name = purchase_row.get("producto", "")
                        product_name = (
                            "" if pd.isna(raw_product_name) else str(raw_product_name).strip()
                        )
                        normalized_product = normalize_kyte_text(product_name)
                        if any(
                            re.search(
                                rf"(?<!\w){re.escape(normalize_kyte_text(alias))}(?!\w)",
                                normalized_product,
                            )
                            for alias in aliases
                        ):
                            purchase_date = purchase_row["fecha_compra"]
                            if not isinstance(purchase_date, date):
                                continue
                            ingredient_rows.append({
                                "fecha": purchase_date,
                                "producto": product_name or ingredient_label,
                                "cantidad": pd.to_numeric(
                                    pd.Series([purchase_row.get("cantidad")]),
                                    errors="coerce",
                                ).iloc[0],
                                "unidad": (
                                    ""
                                    if pd.isna(purchase_row.get("unidad_medida", ""))
                                    else str(purchase_row.get("unidad_medida", "")).strip()
                                ),
                            })
                    if ingredient_rows:
                        ingredient_frame = pd.DataFrame(ingredient_rows)
                        ingredient_frame = (
                            ingredient_frame.groupby(
                                ["fecha", "producto", "unidad"],
                                as_index=False,
                                dropna=False,
                            )["cantidad"]
                            .sum(min_count=1)
                            .sort_values(["fecha", "producto"])
                        )
                        for _, purchase in ingredient_frame.iterrows():
                            purchased_dates.add(purchase["fecha"])
                            quantity = (
                                f"{float(purchase['cantidad']):g}"
                                if pd.notna(purchase["cantidad"])
                                else "cantidad no capturada"
                            )
                            unit = str(purchase["unidad"]).strip()
                            amount = f"{quantity} {unit}".strip()
                            purchase_details.append(
                                f"{purchase['producto']}: "
                                f"{format_short_spanish_date(purchase['fecha'])} - {amount}"
                            )

        comparable = ingredient_groups is not None
        produced_days = len(produced_dates)
        purchased_days = float(len(purchased_dates)) if comparable else float("nan")
        day_difference = produced_days - purchased_days if comparable else float("nan")
        rows.append({
            "Preparado": prepared,
            "Compras de insumos principales": (
                " | ".join(purchase_details)
                if purchase_details
                else ("Sin compras registradas" if comparable else "No aplica")
            ),
            "Días con producción > 0": produced_days,
            "Días con compra de insumos": (
                purchased_days
            ),
            "Diferencia de días (producción - compra)": (
                day_difference
            ),
        })
    return pd.DataFrame(rows)

def build_weekly_production_reconciliation(
    week_start,
    component_sales,
    recipes,
    production,
    inventory,
    internal_consumptions=None,
):
    week_end = week_start + timedelta(days=6)
    week_sales = filter_kyte_by_dates(component_sales, week_start, week_end)
    detail, missing = calculate_prepared_demand_detail(week_sales, recipes)
    demand = aggregate_prepared_demand(detail)
    demand_by_prepared = (
        demand.set_index("insumo_preparado")["cantidad"].to_dict()
        if not demand.empty
        else {}
    )
    internal_demand = calculate_internal_prepared_demand(
        internal_consumptions
        if internal_consumptions is not None
        else pd.DataFrame(),
        week_start,
        week_end,
    )
    internal_by_prepared = (
        internal_demand.set_index("insumo_preparado")["cantidad"].to_dict()
        if not internal_demand.empty
        else {}
    )

    production_by_date = {}
    if not production.empty:
        production_by_date = {
            row["fecha"]: row
            for _, row in production.iterrows()
            if isinstance(row["fecha"], date) and week_start <= row["fecha"] <= week_end
        }
    inventory_by_date = {}
    if not inventory.empty:
        inventory_by_date = {
            row["fecha"]: row
            for _, row in inventory.iterrows()
            if isinstance(row["fecha"], date)
        }

    opening_inventory = inventory_by_date.get(week_start)
    closing_inventory = inventory_by_date.get(week_end)
    rows = []
    for item in PRODUCTION_ITEMS:
        product = item["producto"]
        unit = item["unidad"]
        production_column = production_column_for_item(item)
        opening_column = inventory_column_for_item(item, INVENTORY_STAGES[0])
        closing_column = inventory_column_for_item(item, INVENTORY_STAGES[1])
        opening = (
            pd.to_numeric(pd.Series([opening_inventory.get(opening_column)]), errors="coerce").iloc[0]
            if opening_inventory is not None else float("nan")
        )
        closing = (
            pd.to_numeric(pd.Series([closing_inventory.get(closing_column)]), errors="coerce").iloc[0]
            if closing_inventory is not None else float("nan")
        )

        production_values = []
        production_by_day = []
        missing_production_dates = []
        for day_offset in range(7):
            production_date = week_start + timedelta(days=day_offset)
            production_record = production_by_date.get(production_date)
            value = (
                pd.to_numeric(
                    pd.Series([production_record.get(production_column)]),
                    errors="coerce",
                ).iloc[0]
                if production_record is not None
                else float("nan")
            )
            if pd.isna(value):
                missing_production_dates.append(production_date)
            else:
                production_values.append(float(value))
                if value > 0:
                    month_label = (
                        "ene", "feb", "mar", "abr", "may", "jun",
                        "jul", "ago", "sep", "oct", "nov", "dic",
                    )[production_date.month - 1]
                    production_by_day.append(
                        f"{production_date.day} {month_label} - {float(value):g} {unit}"
                    )

        production_total = sum(production_values) if production_values else float("nan")
        production_by_day_label = " | ".join(production_by_day) if production_by_day else "—"
        sales_expected = float(demand_by_prepared.get(product, 0))
        internal_expected = float(internal_by_prepared.get(product, 0))
        expected = sales_expected + internal_expected
        complete = (
            pd.notna(opening)
            and pd.notna(closing)
            and not missing_production_dates
        )
        actual = float(opening) + production_total - float(closing) if complete else float("nan")
        variance = actual - expected if complete else float("nan")
        variance_percent = variance / expected if complete and expected else float("nan")

        status = []
        if pd.isna(opening):
            status.append("Falta inventario inicial del lunes")
        if pd.isna(closing):
            status.append("Falta inventario final del domingo")
        if missing_production_dates:
            missing_labels = ", ".join(
                production_date.strftime("%d/%m")
                for production_date in missing_production_dates
            )
            status.append(f"Falta producción: {missing_labels}")

        rows.append({
            "Preparado": product,
            "Unidad": unit,
            "Consumo teórico por ventas": sales_expected,
            "Consumo interno": internal_expected,
            "Consumo teórico total": expected,
            "Inventario inicial": opening,
            "Producción registrada": production_total,
            "Producción por día": production_by_day_label,
            "Inventario final": closing,
            "Consumo real estimado": actual,
            "Diferencia real - teórico": variance,
            "Diferencia porcentual": variance_percent,
            "Estado": "Completo" if not status else "; ".join(status),
        })

    return pd.DataFrame(rows), demand, missing, detail

def render_kyte_recipe_editor(expanded=False):
    with st.expander(
        "Gramajes considerados por producto (catálogo compartido)",
        expanded=expanded,
    ):
        st.caption(
            "Estos gramajes se usan en Analytics y Producción sugerida. Edita el preparado, "
            "la cantidad por producto y la unidad; al guardar, los análisis vuelven a calcularse "
            "con el catálogo compartido."
        )
        if "kyte_recipe_status" in st.session_state:
            status_type, status_message = st.session_state.pop("kyte_recipe_status")
            getattr(st, status_type)(status_message)
        _, recipe_error = read_kyte_recipe_sheet_records()
        if recipe_error:
            st.warning(
                f"No se pudo leer Google Sheets: {recipe_error} "
                "La copia local del catálogo puede ser temporal."
            )
        recipes = load_kyte_recipes()
        edited = st.data_editor(
            recipes,
            key="kyte_recipe_editor",
            width="stretch",
            hide_index=True,
            num_rows="dynamic",
            column_config={
                "producto_final": st.column_config.TextColumn("Producto vendido"),
                "insumo_preparado": st.column_config.TextColumn("Guisado / insumo"),
                "cantidad_por_unidad": st.column_config.NumberColumn(
                    "Cantidad por producto",
                    min_value=0,
                    step=1,
                ),
                "unidad_consumo": st.column_config.SelectboxColumn(
                    "Unidad",
                    options=["g", "ml", "kg", "L", "piezas"],
                ),
            },
        )
        if st.button("Guardar catálogo de gramajes", key="save_kyte_recipes"):
            success, message = save_kyte_recipes(edited)
            st.session_state["kyte_recipe_status"] = (
                "success" if success else "warning",
                message,
            )
            st.session_state.pop("kyte_recipe_editor", None)
            st.rerun()

def load_kyte_analysis_data(uploaded_file=None):
    if uploaded_file is not None:
        try:
            sales, components, errors = parse_kyte_csv_bytes(uploaded_file.getvalue())
            return sales, components, errors, uploaded_file.name, "", None, None
        except (ValueError, pd.errors.ParserError) as error:
            return pd.DataFrame(), pd.DataFrame(), [], "", "", str(error), None

    local_files = sorted(DATA_DIR.glob("Sales_*.csv"))
    drive_is_configured = (
        get_streamlit_secret_section("gcp_service_account") is not None
        or GSHEETS_CREDS_FILE.is_file()
    )
    drive_error = None
    if drive_is_configured or not local_files:
        try:
            csv_bytes, filename, modified_time = load_kyte_csv_from_drive()
            sales, components, errors = parse_kyte_csv_bytes(csv_bytes)
            return sales, components, errors, filename, modified_time, None, None
        except (RuntimeError, ValueError, pd.errors.ParserError) as error:
            drive_error = error

    if not local_files:
        message = str(drive_error) if drive_error else (
            "No se encontró un CSV local y Google Drive no está configurado."
        )
        return pd.DataFrame(), pd.DataFrame(), [], "", "", message, None
    if len(local_files) > 1:
        message = (
            "Hay varios CSV Sales_*.csv en data. Carga uno manualmente o deja un solo "
            "archivo local."
        )
        if drive_error:
            message += f" Además, falló la carga automática desde Drive: {drive_error}"
        return pd.DataFrame(), pd.DataFrame(), [], "", "", message, None

    source_file = local_files[0]
    try:
        sales, components, errors = parse_kyte_csv_bytes(source_file.read_bytes())
    except (ValueError, pd.errors.ParserError) as error:
        message = f"No se pudo leer {source_file.name}: {error}"
        if drive_error:
            message += f" También falló la carga desde Drive: {drive_error}"
        return pd.DataFrame(), pd.DataFrame(), [], "", "", message, None

    if drive_error:
        source_warning = (
            "No se pudo cargar automáticamente desde Drive; se usa el respaldo local "
            f"{source_file.name}. Error de Drive: {drive_error}"
        )
    else:
        source_warning = (
            "No hay credenciales de Google Drive configuradas; se usa el CSV local. "
            "Conecta Drive para cargar automáticamente su exportación más reciente."
        )
    return sales, components, errors, source_file.name, "", None, source_warning

def normalize_kyte_payment_method(value):
    normalized = normalize_kyte_text(value)
    if normalized in ("cash", "efectivo"):
        return "Efectivo"
    if "debit" in normalized or "debito" in normalized or normalized.endswith("bito"):
        return "Tarjeta débito"
    if "credit" in normalized or "credito" in normalized or normalized.endswith("dito"):
        return "Tarjeta crédito"
    if "transfer" in normalized:
        return "Transferencia"
    if not normalized:
        return "Sin clasificar"
    return "Otros"

def render_sales_cost_timeline(dataframe, date_column, title):
    sorted_data = dataframe.sort_values(date_column).copy()
    sorted_data["_fecha_label"] = pd.to_datetime(sorted_data[date_column]).dt.strftime("%d/%m")
    chart_data = sorted_data.melt(
        id_vars=[date_column, "_fecha_label"],
        value_vars=["Ventas", "Gastos"],
        var_name="Tipo",
        value_name="Monto",
    )
    if len(sorted_data) <= 14:
        x_encoding = alt.X(
            "_fecha_label:N",
            title=None,
            sort=sorted_data["_fecha_label"].tolist(),
            axis=alt.Axis(labelOverlap=False),
        )
    else:
        x_encoding = alt.X(
            f"{date_column}:T",
            title=None,
            axis=alt.Axis(format="%d %b", labelOverlap=False),
        )
    chart = (
        alt.Chart(chart_data)
        .mark_line(point=True)
        .encode(
            x=x_encoding,
            y=alt.Y("Monto:Q", title="Ventas | Gastos", axis=alt.Axis(format="$,.0f")),
            color=alt.Color("Tipo:N", title=None),
            tooltip=[
                alt.Tooltip(f"{date_column}:T", title="Fecha", format="%d/%m/%Y"),
                alt.Tooltip("Tipo:N"),
                alt.Tooltip("Monto:Q", title="Monto", format="$,.2f"),
            ],
        )
        .properties(title=title, height=320)
    )
    st.altair_chart(chart, width="stretch")

def render_purchase_pie_chart(dataframe, label_column, title):
    if dataframe.empty:
        st.info("No hay compras que graficar en este desglose.")
        return
    chart_data = dataframe.copy()
    chart_data["proporcion"] = chart_data["precio_total"] / chart_data["precio_total"].sum()
    chart = (
        alt.Chart(chart_data)
        .mark_arc(outerRadius=95)
        .encode(
            theta=alt.Theta("precio_total:Q", title="Gasto"),
            color=alt.Color(f"{label_column}:N", title=None),
            tooltip=[
                alt.Tooltip(f"{label_column}:N", title="Desglose"),
                alt.Tooltip("precio_total:Q", title="Gasto", format="$,.2f"),
                alt.Tooltip("proporcion:Q", title="Participación", format=".1%"),
            ],
        )
        .properties(title=title, height=280)
    )
    st.altair_chart(chart, width="stretch")

def purchase_supplier_chart_label(row):
    supplier = row.get("proveedor", "")
    detail = row.get("proveedor_detalle", "")
    supplier = "" if pd.isna(supplier) else str(supplier).strip()
    detail = "" if pd.isna(detail) else str(detail).strip()
    if normalize_kyte_text(supplier) == "otro" and detail:
        return detail
    return supplier or "Sin proveedor"

def render_analytics_sales():
    st.markdown('<div class="section-title">Analytics de Kyte</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "Usar otro CSV de ventas (opcional; reemplaza la carga automática)",
        type=["csv"],
        help="Normalmente se usa automáticamente el CSV más reciente de Drive. Este campo solo sirve para analizar otro archivo.",
        key="kyte_sales_upload",
    )
    sales, components, errors, filename, modified_time, error, source_warning = (
        load_kyte_analysis_data(uploaded_file)
    )
    if error:
        st.error(error)
        st.caption(
            "Carga un CSV aquí, coloca un archivo Sales_*.csv en data o configura el acceso a Drive. "
            "Comparte la carpeta con pos-app-sa@laflauteriastreamlit.iam.gserviceaccount.com "
            "y habilita Google Drive API en el proyecto de Google Cloud."
        )
        render_kyte_recipe_editor()
        return

    if source_warning:
        st.warning(source_warning)
    st.caption(
        f"Fuente: {filename}"
        + (f" · Actualizado en Drive: {modified_time}" if modified_time else "")
    )
    if errors:
        st.warning(f"Hay {len(errors)} filas o descripciones que necesitan revisión.")
        with st.expander("Ver errores de lectura"):
            st.dataframe(pd.DataFrame({"detalle": errors}), width="stretch", hide_index=True)
    if sales.empty:
        st.info("El archivo no contiene productos de venta que se hayan podido interpretar.")
        render_kyte_recipe_editor()
        return

    option = st.radio(
        "Periodo de ventas",
        ["Últimos 7 días", "Últimos 30 días", "Fechas específicas"],
        horizontal=True,
    )
    latest_sale_date = max(sales["fecha"])
    if option == "Fechas específicas":
        date_columns = st.columns(2)
        start_date = date_columns[0].date_input(
            "Fecha inicio",
            value=latest_sale_date - timedelta(days=6),
            key="kyte_analytics_start",
        )
        end_date = date_columns[1].date_input(
            "Fecha fin",
            value=latest_sale_date,
            key="kyte_analytics_end",
        )
    else:
        days = 7 if option == "Últimos 7 días" else 30
        end_date = latest_sale_date
        start_date = end_date - timedelta(days=days - 1)
    if end_date < start_date:
        st.warning("La fecha fin no puede ser menor que la fecha inicio.")
        return

    period_sales = filter_kyte_by_dates(sales, start_date, end_date)
    period_components = filter_kyte_by_dates(components, start_date, end_date)
    st.caption(
        f"Mostrando {start_date.strftime('%d/%m/%Y')}–{end_date.strftime('%d/%m/%Y')}"
    )
    if period_sales.empty:
        st.info("No hay ventas de Kyte en el periodo seleccionado.")
        render_kyte_recipe_editor()
        return

    period_tickets = period_sales.drop_duplicates("ticket_id").copy()
    period_tickets["metodo_pago_normalizado"] = period_tickets["metodo_pago"].apply(
        normalize_kyte_payment_method
    )
    purchases, purchases_error = load_purchase_analytics_data()
    if purchases_error:
        st.warning(
            "No se pudieron leer todos los gastos de Google Sheets; se usan los registros locales. "
            f"{purchases_error}"
        )
    if not purchases.empty:
        purchases["fecha_compra"] = pd.to_datetime(
            purchases["fecha_compra"], errors="coerce"
        ).dt.date
        period_purchases = purchases[
            purchases["fecha_compra"].apply(
                lambda value: isinstance(value, date) and start_date <= value <= end_date
            )
        ].copy()
    else:
        period_purchases = purchases.copy()

    total_items = int(period_sales["cantidad"].sum())
    ticket_count = int(len(period_tickets))
    revenue_available = period_tickets["venta_total"].notna().any()
    total_revenue = float(period_tickets["venta_total"].sum()) if revenue_available else 0
    total_expenses = float(pd.to_numeric(
        period_purchases["precio_total"], errors="coerce"
    ).fillna(0).sum()) if not period_purchases.empty else 0
    metric_columns = st.columns(4)
    metric_columns[0].metric("Tickets", ticket_count)
    metric_columns[1].metric("Ventas", money(total_revenue) if revenue_available else "Sin importe")
    metric_columns[2].metric("Gastos de compras", money(total_expenses))
    metric_columns[3].metric(
        "Promedio de productos por ticket",
        f"{total_items / ticket_count:.1f}" if ticket_count else "0",
    )
    if revenue_available:
        payment_totals = period_tickets.groupby("metodo_pago_normalizado")["venta_total"].sum()
        card_total = sum(
            float(payment_totals.get(method, 0))
            for method in ("Tarjeta débito", "Tarjeta crédito")
        )
        payment_columns = st.columns(3)
        payment_columns[0].metric(
            "Venta en efectivo",
            money(float(payment_totals.get("Efectivo", 0))),
        )
        payment_columns[1].metric("Venta con tarjeta", money(card_total))
        payment_columns[2].metric(
            "Otros pagos",
            money(float(payment_totals.get("Otros", 0)) + float(payment_totals.get("Sin clasificar", 0))),
        )

    calendar_dates = pd.date_range(start=start_date, end=end_date, freq="D")
    daily_totals = pd.DataFrame({"fecha": calendar_dates})
    daily_totals["fecha"] = daily_totals["fecha"].dt.date
    if revenue_available:
        revenue_by_date = period_tickets.groupby("fecha")["venta_total"].sum(min_count=1)
        daily_totals["Ventas"] = daily_totals["fecha"].map(revenue_by_date).fillna(0)
    else:
        daily_totals["Ventas"] = 0
    if period_purchases.empty:
        daily_totals["Gastos"] = 0
    else:
        expense_by_date = period_purchases.groupby("fecha_compra")["precio_total"].sum()
        daily_totals["Gastos"] = daily_totals["fecha"].map(expense_by_date).fillna(0)
    st.subheader("Ventas y gastos por día")
    if revenue_available:
        render_sales_cost_timeline(daily_totals, "fecha", "Ventas y gastos por día")
    else:
        st.warning(
            "El CSV no incluye importes en la columna Total; se muestran los gastos, "
            "pero no se puede calcular la venta en pesos."
        )
        expense_daily = daily_totals[["fecha", "Gastos"]].melt(
            id_vars=["fecha"], var_name="Tipo", value_name="Monto"
        )
        st.line_chart(expense_daily.set_index("fecha")["Monto"])

    with st.expander("Ver totales exactos por día"):
        daily_display = daily_totals.rename(columns={
            "fecha": "Fecha",
            "Ventas": "Ventas",
            "Gastos": "Gastos",
        }).copy()
        daily_display["Fecha"] = daily_display["Fecha"].apply(
            lambda value: value.strftime("%d/%m/%Y")
        )
        if not revenue_available:
            daily_display = daily_display.drop(columns=["Ventas"])
        st.dataframe(
            daily_display,
            width="stretch",
            hide_index=True,
            column_config={
                column: st.column_config.NumberColumn(column, format="$%.2f")
                for column in ["Ventas", "Gastos"]
                if column in daily_display.columns
            },
        )

    selected_days = (end_date - start_date).days + 1
    if selected_days >= 7:
        weekly_source = daily_totals.copy()
        weekly_source["fecha"] = pd.to_datetime(weekly_source["fecha"])
        weekly_source["inicio_semana"] = (
            weekly_source["fecha"] - pd.to_timedelta(weekly_source["fecha"].dt.weekday, unit="D")
        )
        weekly_totals = (
            weekly_source.groupby("inicio_semana", as_index=False)[["Ventas", "Gastos"]]
            .sum()
            .sort_values("inicio_semana")
        )
        st.subheader("Ventas y gastos por semana")
        if revenue_available:
            render_sales_cost_timeline(
                weekly_totals,
                "inicio_semana",
                "Semana con inicio en lunes",
            )
        else:
            st.info("No se muestran ventas semanales porque el CSV no contiene importes.")
        if revenue_available:
            weekday_sales = period_tickets.copy()
            weekday_sales["weekday"] = pd.to_datetime(weekday_sales["fecha"]).dt.weekday
            weekday_sales = weekday_sales.groupby("weekday")["venta_total"].sum()
        else:
            weekday_sales = pd.Series(dtype=float)
        if not period_purchases.empty:
            weekday_expenses = period_purchases.copy()
            weekday_expenses["weekday"] = pd.to_datetime(
                weekday_expenses["fecha_compra"]
            ).dt.weekday
            weekday_expenses = weekday_expenses.groupby("weekday")["precio_total"].sum()
        else:
            weekday_expenses = pd.Series(dtype=float)
        weekday_frame = pd.DataFrame({
            "Día": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
            "Ventas": [weekday_sales.get(day, 0) for day in range(7)],
            "Gastos": [weekday_expenses.get(day, 0) for day in range(7)],
        })
        if revenue_available:
            st.subheader("Ventas y gastos por día de la semana")
            weekday_long = weekday_frame.melt(
                id_vars=["Día"], var_name="Tipo", value_name="Monto"
            )
            weekday_chart = (
                alt.Chart(weekday_long)
                .mark_bar()
                .encode(
                    x=alt.X("Día:N", sort=weekday_frame["Día"].tolist(), title=None),
                    xOffset="Tipo:N",
                    y=alt.Y("Monto:Q", title="Ventas | Gastos", axis=alt.Axis(format="$,.0f")),
                    color=alt.Color("Tipo:N", title=None),
                    tooltip=[
                        alt.Tooltip("Día:N"),
                        alt.Tooltip("Tipo:N"),
                        alt.Tooltip("Monto:Q", title="Monto", format="$,.2f"),
                    ],
                )
                .properties(height=280)
            )
            st.altair_chart(weekday_chart, width="stretch")
        if not period_purchases.empty:
            weekly_expense_products = period_purchases.copy()
            weekly_expense_products["inicio_semana"] = pd.to_datetime(
                weekly_expense_products["fecha_compra"]
            ).apply(lambda value: value - timedelta(days=value.weekday()))
            top_expense_products = (
                weekly_expense_products.groupby("producto")["precio_total"]
                .sum()
                .nlargest(10)
                .index
            )
            weekly_expense_products = weekly_expense_products[
                weekly_expense_products["producto"].isin(top_expense_products)
            ].groupby(
                ["inicio_semana", "producto"], as_index=False
            )["precio_total"].sum()
            st.subheader("Gastos de compras por producto y semana")
            weekly_expense_chart = (
                alt.Chart(weekly_expense_products)
                .mark_bar()
                .encode(
                    x=alt.X("inicio_semana:T", title="Semana (inicio lunes)", axis=alt.Axis(format="%d %b")),
                    y=alt.Y("precio_total:Q", title="Gasto", axis=alt.Axis(format="$,.0f")),
                    color=alt.Color("producto:N", title="Producto"),
                    tooltip=[
                        alt.Tooltip("inicio_semana:T", title="Semana", format="%d/%m/%Y"),
                        alt.Tooltip("producto:N", title="Producto"),
                        alt.Tooltip("precio_total:Q", title="Gasto", format="$,.2f"),
                    ],
                )
                .properties(height=300)
            )
            st.altair_chart(weekly_expense_chart, width="stretch")
            weekly_expense_categories = period_purchases.copy()
            weekly_expense_categories["inicio_semana"] = pd.to_datetime(
                weekly_expense_categories["fecha_compra"]
            ).apply(lambda value: value - timedelta(days=value.weekday()))
            weekly_expense_categories = (
                weekly_expense_categories.groupby(
                    ["inicio_semana", "categoria"], as_index=False
                )["precio_total"]
                .sum()
            )
            weekly_expense_categories["proporcion"] = (
                weekly_expense_categories["precio_total"]
                / weekly_expense_categories.groupby("inicio_semana")["precio_total"].transform("sum")
            )
            st.subheader("Distribución semanal de gastos por categoría")
            expense_mix_chart = (
                alt.Chart(weekly_expense_categories)
                .mark_bar()
                .encode(
                    x=alt.X("inicio_semana:T", title="Semana (inicio lunes)", axis=alt.Axis(format="%d %b")),
                    y=alt.Y("proporcion:Q", stack="zero", title="Porcentaje", axis=alt.Axis(format="%")),
                    color=alt.Color("categoria:N", title="Categoría"),
                    tooltip=[
                        alt.Tooltip("inicio_semana:T", title="Semana", format="%d/%m/%Y"),
                        alt.Tooltip("categoria:N", title="Categoría"),
                        alt.Tooltip("precio_total:Q", title="Gasto", format="$,.2f"),
                        alt.Tooltip("proporcion:Q", title="Porcentaje", format=".1%"),
                    ],
                )
                .properties(height=300)
            )
            st.altair_chart(expense_mix_chart, width="stretch")

    if revenue_available:
        payment_daily = (
            period_tickets.groupby(
                ["fecha", "metodo_pago_normalizado"], as_index=False
            )["venta_total"]
            .sum()
        )
        st.subheader("Ventas por día y método de pago")
        payment_chart = (
            alt.Chart(payment_daily)
            .mark_bar()
            .encode(
                x=alt.X("fecha:T", title=None, axis=alt.Axis(format="%d %b")),
                y=alt.Y("venta_total:Q", title="Ventas", axis=alt.Axis(format="$,.0f")),
                color=alt.Color("metodo_pago_normalizado:N", title="Método de pago"),
                tooltip=[
                    alt.Tooltip("fecha:T", title="Fecha", format="%d/%m/%Y"),
                    alt.Tooltip("metodo_pago_normalizado:N", title="Método"),
                    alt.Tooltip("venta_total:Q", title="Ventas", format="$,.2f"),
                ],
            )
            .properties(height=280)
        )
        st.altair_chart(payment_chart, width="stretch")

    if not period_purchases.empty:
        st.subheader("Distribución de gastos de compras")
        pie_data = period_purchases.copy()
        pie_data["proveedor_grafica"] = pie_data.apply(
            purchase_supplier_chart_label,
            axis=1,
        )
        supplier_pie = (
            pie_data.groupby("proveedor_grafica", as_index=False)["precio_total"]
            .sum()
            .sort_values("precio_total", ascending=False)
        )
        product_pie = (
            pie_data.assign(producto_grafica=pie_data["producto"].fillna("").astype(str).str.strip())
            .groupby("producto_grafica", as_index=False)["precio_total"]
            .sum()
            .sort_values("precio_total", ascending=False)
        )
        product_pie["producto_grafica"] = product_pie["producto_grafica"].replace(
            "", "Sin producto"
        )
        if len(product_pie) > 10:
            other_products = product_pie.iloc[10:]["precio_total"].sum()
            product_pie = product_pie.head(10)
            product_pie = pd.concat(
                [
                    product_pie,
                    pd.DataFrame([{
                        "producto_grafica": "Otros",
                        "precio_total": other_products,
                    }]),
                ],
                ignore_index=True,
            )
        category_pie = (
            pie_data.assign(categoria_grafica=pie_data["categoria"].fillna("Sin categoría"))
            .groupby("categoria_grafica", as_index=False)["precio_total"]
            .sum()
            .sort_values("precio_total", ascending=False)
        )
        pie_columns = st.columns(3)
        with pie_columns[0]:
            render_purchase_pie_chart(supplier_pie, "proveedor_grafica", "Gasto por proveedor")
        with pie_columns[1]:
            render_purchase_pie_chart(product_pie, "producto_grafica", "Gasto por producto")
        with pie_columns[2]:
            render_purchase_pie_chart(category_pie, "categoria_grafica", "Gasto por categoría")

        st.subheader("Gastos de compras por categoría")
        expense_categories = (
            period_purchases.groupby("categoria", as_index=False)["precio_total"]
            .sum()
            .sort_values("precio_total", ascending=False)
        )
        expense_columns = st.columns([3, 2])
        with expense_columns[0]:
            st.bar_chart(
                expense_categories.set_index("categoria")["precio_total"],
                horizontal=True,
            )
        with expense_columns[1]:
            st.dataframe(
                expense_categories.rename(columns={"categoria": "Categoría", "precio_total": "Gasto"}),
                width="stretch",
                hide_index=True,
                column_config={"Gasto": st.column_config.NumberColumn(format="$%.2f")},
            )
        expense_products = (
            period_purchases.groupby(["categoria", "producto"], as_index=False)["precio_total"]
            .sum()
            .sort_values("precio_total", ascending=False)
            .head(15)
        )
        st.subheader("Productos con mayor gasto")
        st.dataframe(
            expense_products.rename(columns={
                "categoria": "Categoría",
                "producto": "Producto",
                "precio_total": "Gasto",
            }),
            width="stretch",
            hide_index=True,
            column_config={"Gasto": st.column_config.NumberColumn(format="$%.2f")},
        )
    else:
        st.subheader("Distribución de gastos de compras")
        st.info("No hay compras registradas en este periodo; por eso las gráficas circulares están vacías.")

    product_summary = (
        period_sales.groupby(["categoria", "producto_final"], as_index=False)["cantidad"]
        .sum()
        .sort_values("cantidad", ascending=False)
    )
    st.subheader("Productos vendidos")
    chart_columns = st.columns([3, 2])
    with chart_columns[0]:
        product_chart_data = (
            product_summary.groupby("producto_final", as_index=False)["cantidad"]
            .sum()
            .sort_values("cantidad", ascending=False)
        )
        product_chart = (
            alt.Chart(product_chart_data)
            .mark_bar()
            .encode(
                x=alt.X("cantidad:Q", title="Unidades"),
                y=alt.Y(
                    "producto_final:N",
                    title=None,
                    sort=alt.SortField(field="cantidad", order="descending"),
                ),
                tooltip=[
                    alt.Tooltip("producto_final:N", title="Producto"),
                    alt.Tooltip("cantidad:Q", title="Unidades"),
                ],
            )
            .properties(height=max(240, len(product_chart_data) * 24))
        )
        st.altair_chart(product_chart, width="stretch")
    with chart_columns[1]:
        st.dataframe(product_summary, width="stretch", hide_index=True)

    component_summary = (
        period_components.groupby("producto_final", as_index=False)["cantidad"]
        .sum()
        .sort_values("cantidad", ascending=False)
    ) if not period_components.empty else pd.DataFrame(
        columns=["producto_final", "cantidad"]
    )
    st.subheader("Unidades por producto (incluye componentes de combos)")
    st.dataframe(component_summary, width="stretch", hide_index=True)

    if selected_days >= 7 and not period_components.empty:
        weekly_components = period_components.copy()
        weekly_components["inicio_semana"] = pd.to_datetime(
            weekly_components["fecha"]
        ).apply(lambda value: value - timedelta(days=value.weekday()))
        top_products = (
            weekly_components.groupby("producto_final")["cantidad"]
            .sum()
            .nlargest(6)
            .index
        )
        weekly_products = weekly_components[
            weekly_components["producto_final"].isin(top_products)
        ]
        weekly_products = (
            weekly_products.groupby(
                ["inicio_semana", "producto_final"], as_index=False
            )["cantidad"]
            .sum()
        )
        st.subheader("Unidades vendidas por producto y semana")
        weekly_product_chart = (
            alt.Chart(weekly_products)
            .mark_bar()
            .encode(
                x=alt.X("inicio_semana:T", title="Semana (inicio lunes)", axis=alt.Axis(format="%d %b")),
                y=alt.Y("cantidad:Q", title="Unidades"),
                color=alt.Color("producto_final:N", title="Producto"),
                tooltip=[
                    alt.Tooltip("inicio_semana:T", title="Semana", format="%d/%m/%Y"),
                    alt.Tooltip("producto_final:N", title="Producto"),
                    alt.Tooltip("cantidad:Q", title="Unidades"),
                ],
            )
            .properties(height=300)
        )
        st.altair_chart(weekly_product_chart, width="stretch")

    recipes = load_kyte_recipes()
    demand, missing = calculate_prepared_demand(period_components, recipes)
    st.subheader("Consumo estimado de guisados e insumos")
    if demand.empty:
        st.info("Agrega gramajes al catálogo para calcular consumo estimado.")
    else:
        st.bar_chart(
            demand.set_index("insumo_preparado")["cantidad"],
            horizontal=True,
        )
        st.dataframe(demand, width="stretch", hide_index=True)

    production, production_error = load_production()
    if production_error:
        st.warning(f"No pude leer toda la producción de Google Sheets: {production_error}")
    production_long = production_to_long(production)
    production_period = production_long[
        production_long["fecha"].apply(
            lambda value: isinstance(value, date) and start_date <= value <= end_date
        )
    ] if not production_long.empty else production_long
    actual = (
        production_period.groupby("producto_preparado", as_index=False)["cantidad"]
        .sum()
        .rename(columns={
            "producto_preparado": "insumo_preparado",
            "cantidad": "produccion_registrada",
        })
    ) if not production_period.empty else pd.DataFrame(
        columns=["insumo_preparado", "produccion_registrada"]
    )
    prepared_names = {item["producto"] for item in PRODUCTION_ITEMS}
    comparison = demand[demand["insumo_preparado"].isin(prepared_names)].merge(
        actual,
        on="insumo_preparado",
        how="left",
    )
    if not comparison.empty:
        comparison["produccion_registrada"] = comparison["produccion_registrada"].fillna(0)
        comparison["diferencia"] = (
            comparison["produccion_registrada"] - comparison["cantidad"]
        ).round(3)
        comparison = comparison.rename(columns={
            "cantidad": "consumo_estimado",
            "unidad": "unidad_consumo",
        })
        st.subheader("Producción registrada vs consumo estimado")
        st.dataframe(comparison, width="stretch", hide_index=True)
    if not missing.empty:
        st.warning(
            "Estos productos vendidos no tienen una receta completa o compatible en el catálogo."
        )
        st.dataframe(missing, width="stretch", hide_index=True)
    render_kyte_recipe_editor()

def internal_final_product_options(existing_records):
    products = load_products()
    options = {}
    prices = {}
    for product in products:
        name = str(product["nombre"]).strip()
        if not name:
            continue
        options[name] = name
        prices[name] = float(product.get("precio", 0))
        if product.get("tipo") in ("flauta_individual", "agua", "refresco", "bolis"):
            for variant in get_variant_options(product["producto_id"], "Sabor"):
                label = f"{name} - {variant}"
                options[label] = label
                prices[label] = prices[name]
    for recipe in DEFAULT_KYTE_RECIPES:
        name = str(recipe["producto_final"]).strip()
        if name:
            options.setdefault(name, name)
            prices.setdefault(name, 0.0)
    if not existing_records.empty:
        for name in existing_records["producto_final"].dropna().astype(str):
            name = name.strip()
            if name:
                options.setdefault(name, name)
                prices.setdefault(name, 0.0)
    options["Otro producto final"] = "Otro producto final"
    prices["Otro producto final"] = 0.0
    return sorted(options), prices

def render_internal_consumption_sync(kind, records):
    pending_count = int(
        records["sincronizado_gsheets"]
        .astype(str)
        .str.strip()
        .str.casefold()
        .ne("si")
        .sum()
    ) if not records.empty else 0
    if not pending_count:
        return
    st.warning(f"Hay {pending_count} consumo(s) guardados localmente pendientes de sincronizar.")
    if st.button(
        f"Reintentar sincronización ({pending_count})",
        key=f"sync_internal_consumption_{kind}",
    ):
        success, message = sync_pending_internal_consumption(kind)
        (st.success if success else st.error)(message)
        st.rerun()

def render_internal_consumption(empleado):
    st.markdown('<div class="section-title">Consumo interno</div>', unsafe_allow_html=True)
    st.caption(
        "Registra en secciones separadas los productos finales y los preparados/ingredientes. "
        "El consumo de productos finales estima el crédito mensual; solo los preparados ligados "
        "al inventario se agregan a la comparación de Analytics."
    )
    final_records, final_error = load_internal_consumption("producto_final")
    prepared_records, prepared_error = load_internal_consumption("preparado")
    if final_error:
        st.warning(
            "Google Sheets no está disponible para productos finales; "
            f"se muestran los registros locales. {final_error}"
        )
    if prepared_error:
        st.warning(
            "Google Sheets no está disponible para preparados; "
            f"se muestran los registros locales. {prepared_error}"
        )

    final_tab, prepared_tab = st.tabs(
        ["Productos finales", "Preparados e ingredientes"]
    )
    with final_tab:
        st.subheader("Registrar consumo de producto final")
        if not load_team_members():
            st.warning("Activa al menos un colaborador en Configuración > Equipo.")
        else:
            product_options, product_prices = internal_final_product_options(final_records)
            with st.form("internal_final_consumption_form"):
                consumption_date = st.date_input(
                    "Fecha de consumo",
                    value=today_cdmx(),
                    key="internal_final_consumption_date",
                )
                collaborator = st.selectbox(
                    "Colaborador que consumió",
                    options=load_team_members(),
                    key="internal_final_consumption_collaborator",
                )
                selected_product = st.selectbox(
                    "Producto final",
                    options=product_options,
                    key="internal_final_consumption_product",
                )
                custom_product = ""
                if selected_product == "Otro producto final":
                    custom_product = st.text_input(
                        "Nombre del producto final",
                        key="internal_final_consumption_custom_product",
                    )
                quantity, unit_price = st.columns(2)
                with quantity:
                    consumed_quantity = st.number_input(
                        "Cantidad",
                        min_value=0.01,
                        value=1.0,
                        step=1.0,
                        key="internal_final_consumption_quantity",
                    )
                product_name = (
                    custom_product.strip()
                    if selected_product == "Otro producto final"
                    else selected_product
                )
                with unit_price:
                    unit_amount = st.number_input(
                        "Monto por unidad ($)",
                        min_value=0.0,
                        value=float(product_prices[selected_product]),
                        step=1.0,
                        format="%.2f",
                        key=f"internal_final_consumption_price_{slug(selected_product)}",
                    )
                submitted = st.form_submit_button(
                    "Registrar consumo de producto final",
                    type="primary",
                    width="stretch",
                )
            amount_total = float(consumed_quantity) * float(unit_amount)
            st.metric("Monto estimado del consumo", money(amount_total))
            if submitted:
                if not product_name:
                    st.error("Escribe el nombre del producto final.")
                else:
                    timestamp = now_cdmx()
                    success, message = save_internal_consumption(
                        "producto_final",
                        {
                            "consumo_id": str(uuid.uuid4()),
                            "fecha": consumption_date.isoformat(),
                            "colaborador": collaborator,
                            "producto_final": product_name,
                            "cantidad": float(consumed_quantity),
                            "monto_unitario": float(unit_amount),
                            "monto_total": round(amount_total, 2),
                            "registrado_por": empleado,
                            "fecha_hora_registro": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                        },
                    )
                    (st.success if success else st.warning)(message)
                    final_records, final_error = load_internal_consumption("producto_final")

        st.subheader("Crédito mensual de productos finales")
        selected_month = st.date_input(
            "Mes que quieres consultar",
            value=today_cdmx(),
            key="internal_consumption_month",
        )
        month_start = selected_month.replace(day=1)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        month_records = final_records[
            final_records["fecha"].apply(
                lambda value: isinstance(value, date) and month_start <= value <= month_end
            )
        ].copy()
        employees = list(dict.fromkeys(
            load_team_members()
            + final_records["colaborador"].dropna().astype(str).tolist()
        ))
        spent = (
            month_records.groupby("colaborador")["monto_total"].sum().to_dict()
            if not month_records.empty
            else {}
        )
        credit_summary = pd.DataFrame([
            {
                "Colaborador": name,
                "Crédito mensual": 500.0,
                "Consumido": float(spent.get(name, 0)),
                "Disponible": max(0.0, 500.0 - float(spent.get(name, 0))),
            }
            for name in employees
        ])
        if credit_summary.empty:
            st.info("Aún no hay colaboradores ni consumos registrados.")
        else:
            st.dataframe(
                credit_summary,
                width="stretch",
                hide_index=True,
                column_config={
                    column: st.column_config.NumberColumn(column, format="$%.2f")
                    for column in ["Crédito mensual", "Consumido", "Disponible"]
                },
            )
        if not month_records.empty:
            st.subheader("Detalle de productos finales del mes")
            st.dataframe(
                month_records[
                    ["fecha", "colaborador", "producto_final", "cantidad", "monto_unitario", "monto_total"]
                ].sort_values(["fecha", "colaborador"]),
                width="stretch",
                hide_index=True,
                column_config={
                    "fecha": st.column_config.DateColumn("Fecha"),
                    "monto_unitario": st.column_config.NumberColumn(
                        "Monto unitario", format="$%.2f"
                    ),
                    "monto_total": st.column_config.NumberColumn("Monto total", format="$%.2f"),
                },
            )
        render_internal_consumption_sync("producto_final", final_records)

    with prepared_tab:
        st.subheader("Registrar consumo de preparado o ingrediente")
        if not load_team_members():
            st.warning("Activa al menos un colaborador en Configuración > Equipo.")
        else:
            inventory_products = [item["producto"] for item in PRODUCTION_ITEMS]
            other_option = "Otro (sin afectar conciliación)"
            prepared_options = inventory_products + [other_option]
            with st.form("internal_prepared_consumption_form"):
                consumption_date = st.date_input(
                    "Fecha de consumo",
                    value=today_cdmx(),
                    key="internal_prepared_consumption_date",
                )
                collaborator = st.selectbox(
                    "Colaborador que consumió",
                    options=load_team_members(),
                    key="internal_prepared_consumption_collaborator",
                )
                selected_prepared = st.selectbox(
                    "Preparado o ingrediente",
                    options=prepared_options,
                    key="internal_prepared_consumption_item",
                )
                custom_prepared = ""
                if selected_prepared == other_option:
                    custom_prepared = st.text_input(
                        "Nombre del preparado o ingrediente",
                        key="internal_prepared_consumption_custom_item",
                    )
                    unit_options = ["g", "kg", "ml", "L", "piezas", "unidades"]
                else:
                    target_unit = next(
                        item["unidad"]
                        for item in PRODUCTION_ITEMS
                        if item["producto"] == selected_prepared
                    )
                    unit_options = ["g", "kg"] if target_unit == "kg" else ["ml", "L"]
                default_quantity = (
                    100.0 if unit_options[0] in ("g", "ml") else 0.1
                )
                quantity_step = (
                    50.0 if unit_options[0] in ("g", "ml") else 0.1
                )
                amount_column, unit_column = st.columns(2)
                with amount_column:
                    consumed_quantity = st.number_input(
                        "Cantidad consumida",
                        min_value=0.01,
                        value=default_quantity,
                        step=quantity_step,
                        format="%.2f",
                        key=f"internal_prepared_consumption_quantity_{slug(selected_prepared)}",
                    )
                with unit_column:
                    consumption_unit = st.selectbox(
                        "Unidad",
                        options=unit_options,
                        key=f"internal_prepared_consumption_unit_{slug(selected_prepared)}",
                    )
                detail = st.text_input(
                    "Descripción adicional (opcional)",
                    placeholder="Ej. fajitas de pollo",
                    key="internal_prepared_consumption_detail",
                )
                prepared_submitted = st.form_submit_button(
                    "Registrar consumo de preparado",
                    type="primary",
                    width="stretch",
                )
            prepared_name = (
                custom_prepared.strip()
                if selected_prepared == other_option
                else selected_prepared
            )
            if prepared_submitted:
                if not prepared_name:
                    st.error("Escribe el nombre del preparado o ingrediente.")
                else:
                    timestamp = now_cdmx()
                    success, message = save_internal_consumption(
                        "preparado",
                        {
                            "consumo_id": str(uuid.uuid4()),
                            "fecha": consumption_date.isoformat(),
                            "colaborador": collaborator,
                            "insumo_preparado": prepared_name,
                            "detalle": detail.strip(),
                            "cantidad": float(consumed_quantity),
                            "unidad": consumption_unit,
                            "registrado_por": empleado,
                            "fecha_hora_registro": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                        },
                    )
                    (st.success if success else st.warning)(message)
                    prepared_records, prepared_error = load_internal_consumption("preparado")
            st.info(
                "Los consumos asociados a un preparado del inventario (por ejemplo, Pollo preparado) "
                "se agregan al consumo teórico semanal de Analytics. Los registros en “Otro” se "
                "conservan aquí, pero no alteran esa comparación."
            )
        if not prepared_records.empty:
            st.subheader("Historial de preparados e ingredientes")
            st.dataframe(
                prepared_records[
                    ["fecha", "colaborador", "insumo_preparado", "detalle", "cantidad", "unidad"]
                ].sort_values(["fecha", "colaborador"]),
                width="stretch",
                hide_index=True,
                column_config={
                    "fecha": st.column_config.DateColumn("Fecha"),
                    "cantidad": st.column_config.NumberColumn("Cantidad", format="%.3f"),
                },
            )
        else:
            st.info("Aún no hay consumos de preparados registrados.")
        render_internal_consumption_sync("preparado", prepared_records)

def render_weekly_production_reconciliation():
    st.markdown("### Producción vs ventas")
    st.caption(
        "Compara el consumo teórico de las recetas con el consumo inferido por "
        "inventario inicial + producción registrada − inventario final."
    )
    uploaded_file = st.file_uploader(
        "Usar otro CSV de ventas (opcional)",
        type=["csv"],
        help="Este archivo reemplaza la fuente automática solo para este análisis.",
        key="weekly_reconciliation_sales_upload",
    )
    sales, components, errors, filename, modified_time, error, source_warning = (
        load_kyte_analysis_data(uploaded_file)
    )
    if error:
        st.error(error)
        st.caption(
            "Carga un CSV de ventas o configura la fuente automática de Kyte. "
            "La comparación requiere ventas interpretables, recetas, producción e inventario."
        )
        render_kyte_recipe_editor(expanded=True)
        return
    if source_warning:
        st.warning(source_warning)
    st.caption(
        f"Fuente: {filename}"
        + (f" · Actualizado en Drive: {modified_time}" if modified_time else "")
    )
    if errors:
        st.warning(f"{len(errors)} filas o descripciones de ventas necesitan revisión.")
    if sales.empty or components.empty:
        st.info("El archivo no contiene ventas interpretables para comparar.")
        render_kyte_recipe_editor(expanded=True)
        return

    sale_dates = [
        sale_date for sale_date in sales["fecha"]
        if isinstance(sale_date, date)
    ]
    if not sale_dates:
        st.info("No se encontraron fechas válidas para seleccionar una semana.")
        render_kyte_recipe_editor(expanded=True)
        return
    first_week_start = min(sale_dates)
    first_week_start -= timedelta(days=first_week_start.weekday())
    last_week_start = max(sale_dates)
    last_week_start -= timedelta(days=last_week_start.weekday())
    selected_week_date = st.date_input(
        "Fecha de la semana (se analizará de lunes a domingo)",
        value=last_week_start,
        min_value=first_week_start,
        max_value=last_week_start + timedelta(days=6),
        help="Elige cualquier fecha de la semana; el análisis la ajusta al lunes correspondiente.",
        key="weekly_reconciliation_week_date",
    )
    week_start = selected_week_date - timedelta(days=selected_week_date.weekday())
    week_end = week_start + timedelta(days=6)
    st.caption(
        "Para cerrar la comparación deben existir inventario inicial del lunes, "
        "inventario final del domingo y cantidades de producción capturadas para cada día."
    )
    recipes = load_kyte_recipes()
    production, production_error = load_production()
    inventory, inventory_error = load_inventory()
    if production_error:
        st.warning(
            f"No se pudo leer toda la producción de Google Sheets; "
            f"se usan los registros disponibles: {production_error}"
        )
    if inventory_error:
        st.warning(
            f"No se pudo leer todo el inventario de Google Sheets; "
            f"se usan los registros disponibles: {inventory_error}"
        )
    purchases, purchases_error = load_purchase_analytics_data()
    if purchases_error:
        st.warning(
            "No se pudieron leer todas las compras de Google Sheets; "
            f"se usan las compras disponibles: {purchases_error}"
        )
    internal_consumptions, internal_error = load_internal_consumption("preparado")
    if internal_error:
        st.warning(
            "No se pudo leer toda la hoja de consumo de preparados; "
            f"se usan los registros locales disponibles: {internal_error}"
        )

    comparison, demand, missing, sales_detail = build_weekly_production_reconciliation(
        week_start,
        components,
        recipes,
        production,
        inventory,
        internal_consumptions,
    )
    purchase_activity = build_weekly_purchase_activity(
        week_start,
        production,
        purchases,
    )
    comparison = comparison.merge(
        purchase_activity,
        on="Preparado",
        how="left",
        validate="one_to_one",
    )
    st.caption(
        f"Semana analizada: {week_start.strftime('%d/%m/%Y')}–"
        f"{week_end.strftime('%d/%m/%Y')}"
    )
    st.caption(
        "Los días con compra cuentan fechas distintas con compras registradas del insumo "
        "principal; la diferencia es días producidos menos días con compra. Las cantidades "
        "compradas conservan la unidad capturada y pueden no haberse consumido esa misma semana. "
        "Insumos considerados: pollo para Pollo preparado, res para Birria, cerdo/puerco para "
        "Tinga y Cochinita pibil, y papa más chorizo para Papa con chorizo. En preparados sin "
        "insumo configurado, el detalle dice No aplica y los conteos de compra y diferencia quedan vacíos."
    )
    st.caption(
        "El consumo interno de preparados ligado a un producto del inventario se suma al "
        "consumo teórico de ventas. Los productos finales registrados en Consumo interno no se suman."
    )
    complete_rows = comparison[comparison["Estado"] == "Completo"]
    excess_rows = complete_rows[
        complete_rows["Diferencia real - teórico"] > 0.001
    ]
    metric_columns = st.columns(3)
    metric_columns[0].metric("Preparados comparables", len(complete_rows))
    metric_columns[1].metric("Con consumo superior a receta", len(excess_rows))
    metric_columns[2].metric(
        "Productos vendidos sin receta",
        int(missing["producto_final"].nunique()) if not missing.empty else 0,
    )

    if not complete_rows.empty:
        chart_data = complete_rows.set_index("Preparado")[
            ["Consumo teórico total", "Consumo real estimado"]
        ]
        st.subheader("Consumo teórico vs consumo real estimado")
        st.bar_chart(chart_data)
    else:
        st.info(
            "Aún no hay preparados con todos los datos necesarios. "
            "Completa los registros de producción diarios y el inventario de apertura/cierre."
        )

    st.subheader("Conciliación semanal por preparado")
    comparison = comparison[
        [
            "Preparado",
            "Unidad",
            "Inventario inicial",
            "Producción registrada",
            "Producción por día",
            "Inventario final",
            "Consumo real estimado",
            "Consumo teórico por ventas",
            "Consumo interno",
            "Consumo teórico total",
            "Diferencia real - teórico",
            "Diferencia porcentual",
            "Estado",
            "Compras de insumos principales",
            "Días con producción > 0",
            "Días con compra de insumos",
            "Diferencia de días (producción - compra)",
        ]
    ]
    for column in [
        "Días con producción > 0",
        "Días con compra de insumos",
        "Diferencia de días (producción - compra)",
    ]:
        comparison[column] = pd.to_numeric(comparison[column], errors="coerce")
    st.dataframe(
        comparison,
        width="stretch",
        hide_index=True,
        column_config={
            column: st.column_config.NumberColumn(
                column,
                format="%.3f",
            )
            for column in [
                "Consumo teórico por ventas",
                "Consumo interno",
                "Consumo teórico total",
                "Inventario inicial",
                "Producción registrada",
                "Inventario final",
                "Consumo real estimado",
                "Diferencia real - teórico",
            ]
        } | {
            "Diferencia porcentual": st.column_config.NumberColumn(
                "Diferencia porcentual",
                format="percent",
            ),
            "Días con producción > 0": st.column_config.NumberColumn(
                "Días con producción > 0",
                format="%.0f",
            ),
            "Días con compra de insumos": st.column_config.NumberColumn(
                "Días con compra de insumos",
                format="%.0f",
            ),
            "Diferencia de días (producción - compra)": st.column_config.NumberColumn(
                "Diferencia de días (producción - compra)",
                format="%.0f",
            ),
        },
    )
    prepared_names = {item["producto"] for item in PRODUCTION_ITEMS}
    internal_week = internal_consumptions[
        internal_consumptions["fecha"].apply(
            lambda value: isinstance(value, date) and week_start <= value <= week_end
        )
        & internal_consumptions["insumo_preparado"].isin(prepared_names)
    ].copy()
    st.subheader("Consumo interno de preparados incluido en el estimado")
    if internal_week.empty:
        st.info("No hay consumo interno de preparados ligado al inventario en esta semana.")
    else:
        st.dataframe(
            internal_week[
                ["fecha", "colaborador", "insumo_preparado", "detalle", "cantidad", "unidad"]
            ].sort_values(["fecha", "insumo_preparado"]),
            width="stretch",
            hide_index=True,
            column_config={
                "fecha": st.column_config.DateColumn("Fecha"),
                "cantidad": st.column_config.NumberColumn("Cantidad", format="%.3f"),
            },
        )

    st.subheader("Productos vendidos que consumen cada preparado")
    if sales_detail.empty:
        st.info(
            "No hay ventas con recetas compatibles que generen consumo teórico en esta semana."
        )
    else:
        for prepared, prepared_sales in sales_detail.groupby(
            "insumo_preparado",
            sort=True,
        ):
            st.markdown(f"**{prepared}**")
            prepared_display = prepared_sales.rename(columns={
                "producto_final": "Producto vendido",
                "unidades_vendidas": "Unidades vendidas",
                "cantidad": "Consumo teórico",
                "unidad": "Unidad",
            }).copy()
            prepared_display["Consumo teórico"] = (
                prepared_display["Consumo teórico"].round(3)
            )
            st.dataframe(
                prepared_display[
                    [
                        "Producto vendido",
                        "Unidades vendidas",
                        "Consumo teórico",
                        "Unidad",
                    ]
                ],
                width="stretch",
                hide_index=True,
                column_config={
                    "Unidades vendidas": st.column_config.NumberColumn(
                        "Unidades vendidas",
                        format="%.0f",
                    ),
                    "Consumo teórico": st.column_config.NumberColumn(
                        "Consumo teórico",
                        format="%.3f",
                    ),
                },
            )
    if not excess_rows.empty:
        st.warning(
            "Hay preparados cuyo consumo inferido supera el consumo esperado por receta. "
            "Es una señal para revisar porcionado, mermas, registros y movimientos de inventario; "
            "por sí sola no identifica la causa."
        )
    if not missing.empty:
        st.warning(
            "Hay productos vendidos sin receta completa o con unidades incompatibles; "
            "no se inventa su consumo teórico."
        )
        st.dataframe(missing, width="stretch", hide_index=True)
    render_kyte_recipe_editor(expanded=True)

def render_analytics():
    if st.button(
        "Actualizar CSV de ventas desde Drive",
        key="refresh_kyte_sales_drive",
        help="Vuelve a buscar el CSV con el periodo más reciente en la carpeta de Kyte.",
    ):
        load_kyte_csv_from_drive.clear()
        st.rerun()

    selected_analytics_section = st.radio(
        "Sección de Analytics",
        ["Ventas y gastos", "Producción vs ventas", "Utilidad por producto"],
        horizontal=True,
        key="analytics_section",
    )
    if selected_analytics_section == "Ventas y gastos":
        render_analytics_sales()
    elif selected_analytics_section == "Producción vs ventas":
        render_weekly_production_reconciliation()
    else:
        render_product_profit_analytics()

def render_product_profit_catalog():
    products = pd.DataFrame(load_products(include_inactive=True))
    if products.empty:
        st.info("Agrega productos al diccionario antes de configurar sus costos.")
        return

    st.caption(
        "El catálogo de productos inicia con costo de producción igual al 50% del precio "
        "final. Ajusta el costo o el precio aquí; los cambios se guardan en el diccionario "
        "y actualizan el análisis. Al asignar precio a un producto nuevo sin costo, se "
        "propone automáticamente un costo del 50%, que también puedes editar."
    )
    editor_data = products[
        ["producto_id", "nombre", "precio", "costo_produccion"]
    ].rename(columns={
        "producto_id": "ID",
        "nombre": "Producto",
        "precio": "Precio final al consumidor",
        "costo_produccion": "Costo de producción",
    })
    edited = st.data_editor(
        editor_data,
        width="stretch",
        hide_index=True,
        disabled=["ID", "Producto"],
        column_config={
            "Precio final al consumidor": st.column_config.NumberColumn(
                min_value=0.0,
                step=1.0,
                format="$%.2f",
            ),
            "Costo de producción": st.column_config.NumberColumn(
                min_value=0.0,
                step=1.0,
                format="$%.2f",
            ),
        },
        key="analytics_product_profit_catalog",
    )
    if st.button("Guardar catálogo de precios y costos", key="save_analytics_profit_catalog"):
        edited["Precio final al consumidor"] = pd.to_numeric(
            edited["Precio final al consumidor"],
            errors="coerce",
        )
        edited["Costo de producción"] = pd.to_numeric(
            edited["Costo de producción"],
            errors="coerce",
        )
        if (
            edited[["Precio final al consumidor", "Costo de producción"]]
            .isna()
            .any()
            .any()
            or (edited[["Precio final al consumidor", "Costo de producción"]] < 0)
            .any()
            .any()
        ):
            st.error("El precio y el costo deben ser números iguales o mayores que cero.")
            return

        updated = products.set_index("producto_id")
        original = updated.copy()
        for _, row in edited.iterrows():
            product_id = row["ID"]
            price = row["Precio final al consumidor"]
            production_cost = row["Costo de producción"]
            if (
                original.loc[product_id, "precio"] == 0
                and original.loc[product_id, "costo_produccion"] == 0
                and price > 0
                and production_cost == 0
            ):
                production_cost = price * 0.5
            updated.loc[product_id, "precio"] = price
            updated.loc[product_id, "costo_produccion"] = production_cost
        save_products_config(updated.reset_index())
        st.success("Catálogo guardado; la utilidad se calcula con estos valores.")
        st.rerun()

def render_product_profit_analytics():
    st.markdown('<div class="section-title">Utilidad por producto</div>', unsafe_allow_html=True)
    render_product_profit_catalog()
    uploaded_file = st.file_uploader(
        "Usar otro CSV de ventas (opcional; reemplaza la carga automática)",
        type=["csv"],
        key="kyte_profit_sales_upload",
    )
    sales, _, errors, filename, modified_time, error, source_warning = (
        load_kyte_analysis_data(uploaded_file)
    )
    if error:
        st.error(error)
        return
    if source_warning:
        st.warning(source_warning)
    st.caption(
        f"Ventas de {filename}"
        + (f" · Actualizado en Drive: {modified_time}" if modified_time else "")
    )
    if errors:
        st.warning(f"Hay {len(errors)} filas o descripciones que necesitan revisión.")

    if sales.empty:
        st.info("El archivo no contiene productos de venta que se hayan podido interpretar.")
        return

    period = st.radio(
        "Periodo de utilidad",
        ["Últimos 7 días", "Últimos 30 días", "Fechas específicas"],
        horizontal=True,
        key="kyte_profit_period",
    )
    latest_sale_date = max(sales["fecha"])
    if period == "Fechas específicas":
        date_columns = st.columns(2)
        start_date = date_columns[0].date_input(
            "Fecha inicio",
            value=latest_sale_date - timedelta(days=6),
            key="kyte_profit_start",
        )
        end_date = date_columns[1].date_input(
            "Fecha fin",
            value=latest_sale_date,
            key="kyte_profit_end",
        )
    else:
        days = 7 if period == "Últimos 7 días" else 30
        end_date = latest_sale_date
        start_date = end_date - timedelta(days=days - 1)
    if end_date < start_date:
        st.warning("La fecha fin no puede ser menor que la fecha inicio.")
        return

    period_sales = filter_kyte_by_dates(sales, start_date, end_date)
    st.caption(f"Mostrando {start_date:%d/%m/%Y}–{end_date:%d/%m/%Y}")
    if period_sales.empty:
        st.info("No hay ventas de Kyte en el periodo seleccionado.")
        return

    report = build_product_profit_report(
        period_sales,
        load_products(include_inactive=True),
    )
    calculable = report.dropna(subset=["Utilidad total estimada"])
    estimated_sales = calculable["Venta estimada"].sum()
    estimated_cost = calculable["Costo total estimado"].sum()
    estimated_profit = calculable["Utilidad total estimada"].sum()
    gross_margin = estimated_profit / estimated_sales if estimated_sales else 0
    metric_columns = st.columns(4)
    metric_columns[0].metric("Venta estimada", money(estimated_sales))
    metric_columns[1].metric("Costo de producción", money(estimated_cost))
    metric_columns[2].metric("Utilidad estimada", money(estimated_profit))
    metric_columns[3].metric("Margen bruto", f"{gross_margin:.1%}")

    not_calculable = report[report["Utilidad total estimada"].isna()]
    if not not_calculable.empty:
        st.warning(
            "Los productos sin precio o costo en el diccionario no se incluyen en los totales. "
            "Agrégalos al diccionario para capturar sus datos."
        )
        if st.button(
            "Agregar productos sin configurar al diccionario",
            key="add_unconfigured_profit_products",
        ):
            products = load_products(include_inactive=True)
            known_names = {
                normalize_kyte_text(product["nombre"])
                for product in products
            }
            used_ids = {str(product["producto_id"]) for product in products}
            new_products = []
            for name in not_calculable["Producto vendido"].drop_duplicates():
                normalized_name = normalize_kyte_text(name)
                if normalized_name in known_names:
                    continue
                base_id = slug(name) or "producto"
                product_id = base_id
                suffix = 2
                while product_id in used_ids:
                    product_id = f"{base_id}_{suffix}"
                    suffix += 1
                used_ids.add(product_id)
                known_names.add(normalized_name)
                new_products.append({
                    "producto_id": product_id,
                    "nombre": str(name).strip(),
                    "categoria": "GENERAL",
                    "precio": 0.0,
                    "costo_produccion": 0.0,
                    "tipo": "simple",
                    "icono": "🍽️",
                    "image_url": "",
                    "requiere_modificador": False,
                    "precio_variable": False,
                    "activo": False,
                })
            if new_products:
                updated_products = pd.concat(
                    [pd.DataFrame(products), pd.DataFrame(new_products)],
                    ignore_index=True,
                )
                save_products_config(updated_products)
                st.rerun()
            st.info("Los productos ya existen en el diccionario.")
        st.caption(
            "Se agregan inactivos para no modificar el catálogo de venta del POS. "
            "Captura su precio y costo en la tabla superior; el precio debe ser mayor que cero."
        )
    st.dataframe(
        report,
        width="stretch",
        hide_index=True,
        column_config={
            "Precio final al consumidor": st.column_config.NumberColumn(format="$%.2f"),
            "Costo de producción": st.column_config.NumberColumn(format="$%.2f"),
            "Utilidad unitaria": st.column_config.NumberColumn(format="$%.2f"),
            "Venta estimada": st.column_config.NumberColumn(format="$%.2f"),
            "Costo total estimado": st.column_config.NumberColumn(format="$%.2f"),
            "Utilidad total estimada": st.column_config.NumberColumn(format="$%.2f"),
            "Margen bruto": st.column_config.NumberColumn(format="percent"),
        },
    )
    st.caption(
        "La venta estimada usa el precio final del diccionario y las unidades del CSV; "
        "no es el importe por producto registrado por Kyte. Para productos con precio variable, "
        "el cálculo usa el precio base del catálogo."
    )

def render_produccion_sugerida():
    st.markdown('<div class="section-title">Producción sugerida</div>', unsafe_allow_html=True)
    st.caption(
        "La sugerencia diaria usa el promedio de consumo estimado de las dos últimas semanas. "
        "También compara el consumo de los últimos 7 días con la producción registrada."
    )
    sales, components, errors, filename, modified_time, error, source_warning = (
        load_kyte_analysis_data()
    )
    if error:
        st.error(error)
        st.caption(
            "Comparte la carpeta con pos-app-sa@laflauteriastreamlit.iam.gserviceaccount.com "
            "como Lector y habilita Google Drive API."
        )
        render_kyte_recipe_editor()
        return
    if source_warning:
        st.warning(source_warning)
    st.caption(
        f"Fuente: {filename}"
        + (f" · Actualizado en Drive: {modified_time}" if modified_time else "")
    )
    if errors:
        st.warning(f"{len(errors)} filas de Kyte necesitan revisión.")
        with st.expander("Ver filas con problemas"):
            st.dataframe(pd.DataFrame({"detalle": errors}), width="stretch", hide_index=True)
    if sales.empty:
        st.info("No hay ventas interpretables para calcular sugerencias.")
        render_kyte_recipe_editor()
        return

    latest_sale_date = max(sales["fecha"])
    default_reference_date = min(today_cdmx() - timedelta(days=1), latest_sale_date)
    reference_date = st.date_input(
        "Último día incluido en el cálculo",
        value=default_reference_date,
        key="suggested_production_reference_date",
    )
    last_week_start = reference_date - timedelta(days=6)
    two_weeks_start = reference_date - timedelta(days=13)
    week_components = filter_kyte_by_dates(components, last_week_start, reference_date)
    two_week_components = filter_kyte_by_dates(components, two_weeks_start, reference_date)
    recipes = load_kyte_recipes()
    week_demand, week_missing = calculate_prepared_demand(week_components, recipes)
    two_week_demand, two_week_missing = calculate_prepared_demand(
        two_week_components,
        recipes,
    )
    production, production_error = load_production()
    if production_error:
        st.warning(f"No pude leer toda la producción de Google Sheets: {production_error}")
    production_long = production_to_long(production)
    production_period = production_long[
        production_long["fecha"].apply(
            lambda value: isinstance(value, date)
            and last_week_start <= value <= reference_date
        )
    ] if not production_long.empty else production_long
    actual = (
        production_period.groupby("producto_preparado", as_index=False)["cantidad"]
        .sum()
        .rename(columns={
            "producto_preparado": "insumo_preparado",
            "cantidad": "produccion_registrada_7_dias",
        })
    ) if not production_period.empty else pd.DataFrame(
        columns=["insumo_preparado", "produccion_registrada_7_dias"]
    )

    production_names = [item["producto"] for item in PRODUCTION_ITEMS]
    demand_lookup = {}
    for dataframe, denominator, quantity_column in [
        (week_demand, 7, "consumo_estimado_7_dias"),
        (two_week_demand, 14, "promedio_diario_14_dias"),
    ]:
        for _, row in dataframe.iterrows():
            key = row["insumo_preparado"]
            if key not in production_names:
                continue
            demand_lookup.setdefault(key, {"unidad": row["unidad"]})
            quantity = float(row["cantidad"])
            demand_lookup[key][quantity_column] = (
                quantity if quantity_column == "consumo_estimado_7_dias"
                else quantity / denominator
            )

    rows = []
    for product in production_names:
        values = demand_lookup.get(product, {})
        week_quantity = values.get("consumo_estimado_7_dias", 0)
        average_quantity = values.get("promedio_diario_14_dias", 0)
        rows.append({
            "insumo_preparado": product,
            "unidad": next(item["unidad"] for item in PRODUCTION_ITEMS if item["producto"] == product),
            "consumo_estimado_7_dias": round(week_quantity, 3),
            "promedio_diario_14_dias": round(average_quantity, 3),
            "sugerencia_para_1_dia": round(average_quantity, 3),
        })
    suggestions = pd.DataFrame(rows).merge(actual, on="insumo_preparado", how="left")
    suggestions["produccion_registrada_7_dias"] = (
        suggestions["produccion_registrada_7_dias"].fillna(0)
    )
    st.caption(
        f"Semana: {last_week_start.strftime('%d/%m/%Y')}–{reference_date.strftime('%d/%m/%Y')} · "
        f"Promedio: {two_weeks_start.strftime('%d/%m/%Y')}–{reference_date.strftime('%d/%m/%Y')}"
    )
    st.dataframe(suggestions, width="stretch", hide_index=True)
    st.bar_chart(
        suggestions.set_index("insumo_preparado")[
            ["consumo_estimado_7_dias", "produccion_registrada_7_dias"]
        ],
        horizontal=True,
    )
    missing = pd.concat([week_missing, two_week_missing], ignore_index=True)
    if not missing.empty:
        missing = missing.drop_duplicates(subset=["producto_final"])
        st.warning(
            "Faltan gramajes o unidades compatibles para algunos productos; "
            "no se incluyen en la sugerencia."
        )
        st.dataframe(missing, width="stretch", hide_index=True)
    render_kyte_recipe_editor()

# =========================
# CORTE DE CAJA
# =========================

def render_corte_caja(empleado):
    st.markdown('<div class="section-title">Corte de caja</div>', unsafe_allow_html=True)
    if "cash_cut_status" in st.session_state:
        status_type, status_message = st.session_state.pop("cash_cut_status")
        getattr(st, status_type)(status_message)
    st.info(
        "Registra las compras del turno seleccionado en la pestaña Compras. "
        "El gasto de caja registradora se calculará automáticamente."
    )

    fecha_corte = st.date_input("Fecha de corte", value=today_cdmx())
    turno_options = shifts_for_date(fecha_corte)
    turno_corte = st.selectbox(
        "Turno",
        options=turno_options,
        key=f"corte_turno_{fecha_corte.isoformat()}",
    )
    corte_ya_existe = cash_cut_exists(fecha_corte, turno_corte)
    if corte_ya_existe:
        st.warning(
            f"Ya existe un corte de {turno_corte} para esta fecha. "
            "Solo se permite uno por turno y día."
        )

    compras = load_purchases()
    compras_dia = compras[compras["fecha_compra"] == fecha_corte].copy()
    compras_dia = compras_dia[
        compras_dia["turno"].apply(normalize_shift) == normalize_shift(turno_corte)
    ].copy()
    compras_caja = filter_cash_purchases_for_cut(compras, fecha_corte, turno_corte)
    purchase_details = summarize_purchases_by_supplier(compras_caja)
    compras_surtido = filter_purchases_for_cut(
        compras,
        fecha_corte,
        turno_corte,
        "Surtido",
    )
    surtido_details = summarize_purchases_by_supplier(compras_surtido)
    compras_caja_registradora = int(
        round(float(pd.to_numeric(compras_caja["precio_total"], errors="coerce").fillna(0).sum()))
    )
    compra_count_col, compra_cash_col = st.columns(2)
    compra_count_col.metric("Compras registradas del turno", len(compras_dia))
    compra_cash_col.metric(
        "Gastado de caja registradora en el turno",
        money_integer(compras_caja_registradora),
    )
    if compras_dia.empty:
        st.warning(
            f"No hay compras registradas para {turno_corte} en esta fecha. "
            "Regístralas primero o confirma que no hubo compras."
        )

    st.divider()
    st.subheader("Cerrar caja")
    compras_confirmadas = st.checkbox(
        "Confirmo que ya registré todas las compras de este día (o que no hubo compras).",
        key=f"corte_compras_confirmadas_{fecha_corte.isoformat()}",
    )
    ventas_cols = st.columns(3)
    with ventas_cols[0]:
        dinero_inicial = st.number_input(
            "Dinero al inicio del día en caja registradora",
            min_value=0,
            value=0,
            step=1,
            format="%d",
            key=f"corte_inicio_{fecha_corte.isoformat()}",
        )
    with ventas_cols[1]:
        venta_total = st.number_input(
            "Venta total",
            min_value=0,
            value=0,
            step=1,
            format="%d",
            key=f"corte_venta_total_{fecha_corte.isoformat()}",
        )
    with ventas_cols[2]:
        venta_terminal = st.number_input(
            "Venta con terminal",
            min_value=0,
            value=0,
            step=1,
            format="%d",
            key=f"corte_venta_terminal_{fecha_corte.isoformat()}",
        )
    ventas_transferencias_col, efectivo_contado_col, _ = st.columns(3)
    with ventas_transferencias_col:
        venta_transferencia = st.number_input(
            "Venta con transferencias",
            min_value=0,
            value=0,
            step=1,
            format="%d",
            key=f"corte_venta_transferencia_{fecha_corte.isoformat()}",
        )
    with efectivo_contado_col:
        efectivo_contado = st.number_input(
            "Efectivo contado al cierre",
            min_value=0,
            value=0,
            step=1,
            format="%d",
            key=f"corte_efectivo_contado_{fecha_corte.isoformat()}",
        )
    nota_corte = st.text_area("Nota del corte", key=f"corte_nota_{fecha_corte.isoformat()}")

    ventas_no_cuadran = venta_terminal + venta_transferencia > venta_total
    if ventas_no_cuadran:
        st.error("La venta con terminal más la venta con transferencias no puede superar la venta total.")
        efectivo_esperado = 0.0
        sobrante_faltante = 0.0
    else:
        efectivo_esperado = (
            dinero_inicial + venta_total - venta_terminal - venta_transferencia
            - compras_caja_registradora
        )
        sobrante_faltante = efectivo_contado - efectivo_esperado
        st.info(
            f"Efectivo esperado = inicio del día + venta total - terminal - transferencias "
            f"- gastos de caja: {money_integer(efectivo_esperado)}"
        )
        if sobrante_faltante > 0:
            st.success(f"Sobrante: {money_integer(sobrante_faltante)}")
        elif sobrante_faltante < 0:
            st.error(f"Faltante: {money_integer(abs(sobrante_faltante))}")
        else:
            st.success("La caja está cuadrada.")

    if st.button(
        "Guardar corte de caja",
        width="stretch",
        type="primary",
        disabled=corte_ya_existe or not compras_confirmadas or ventas_no_cuadran,
    ):
        now = now_cdmx()
        corte_id = f"CJ-{now.strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:8].upper()}"
        row = {
            "corte_id": corte_id,
            "fecha_corte": fecha_corte.strftime("%Y-%m-%d"),
            "turno": turno_corte,
            "fecha_hora": now.strftime("%Y-%m-%d %H:%M:%S"),
            "empleado": empleado,
            "colaborador": empleado,
            "dinero_inicial": dinero_inicial,
            "venta_total": venta_total,
            "venta_efectivo": venta_total - venta_terminal - venta_transferencia,
            "venta_terminal": venta_terminal,
            "venta_tarjeta": venta_terminal,
            "venta_transferencia": venta_transferencia,
            "gastos_caja": compras_caja_registradora,
            "compras_caja_registradora": compras_caja_registradora,
            "compras_registradas_turno": len(compras_dia),
            "detalle_compras_caja": json.dumps(purchase_details, ensure_ascii=False),
            "detalle_compras_surtido": json.dumps(surtido_details, ensure_ascii=False),
            "efectivo_esperado": efectivo_esperado,
            "efectivo_contado": efectivo_contado,
            "sobrante_faltante": sobrante_faltante,
            "nota": nota_corte,
            "sincronizado_gsheets": "No",
            "telegram_estado": "Pendiente",
        }
        row["resumen_registros_dia"] = json.dumps(
            cash_cut_daily_report_lines(row),
            ensure_ascii=False,
        )
        gs_ok, gs_msg = add_cash_cut(row)
        telegram_ok, telegram_msg = send_cash_cut_to_telegram(row)
        messages = [
            f"Corte sincronizado con Google Sheets. {gs_msg}"
            if gs_ok
            else f"Corte guardado localmente, pero no se sincronizó con Google Sheets: {gs_msg}"
        ]
        status_type = "success" if gs_ok else "warning"
        if telegram_ok:
            telegram_partial = (
                "pero no se pudieron adjuntar" in telegram_msg
                or "no se pudieron buscar fotos" in telegram_msg
                or "Errores:" in telegram_msg
                or "parcial" in telegram_msg.casefold()
            )
            status_saved, status_message = update_cash_cut_telegram_status(
                corte_id,
                "Parcial" if telegram_partial else "Enviado",
                turno_corte,
            )
            messages.append(f"Telegram: {telegram_msg}")
            if not status_saved:
                status_type = "warning"
                messages.append(status_message)
            if telegram_partial:
                status_type = "warning"
        else:
            status_type = "warning"
            messages.append(f"Telegram pendiente: {telegram_msg}")
        st.session_state["cash_cut_status"] = (status_type, "\n".join(messages))
        st.rerun()

    st.subheader("Cortes guardados")
    cortes = load_cash_cuts()
    if cortes.empty:
        pendientes_count = 0
    else:
        pendientes_count = int(
            (cortes["sincronizado_gsheets"].astype(str).str.strip().str.lower() != "si").sum()
        )
    if pendientes_count:
        st.warning(f"Hay {pendientes_count} corte(s) pendientes de sincronizar con Google Sheets.")
        if st.button("Reintentar sincronización de cortes", key="btn_sync_cortes_gsheets"):
            synced_count, sync_msg = sync_pending_cash_cuts_to_gsheets()
            if synced_count:
                st.success(sync_msg)
            else:
                st.warning(sync_msg)
            st.rerun()
    if cortes.empty:
        st.info("No hay cortes guardados.")
    else:
        display_columns = {
            "fecha_corte": "Fecha",
            "turno": "Turno",
            "colaborador": "Colaborador",
            "dinero_inicial": "Inicio de caja",
            "venta_total": "Venta total",
            "venta_terminal": "Venta con terminal",
            "venta_transferencia": "Venta con transferencias",
            "gastos_caja": "Gastos descontados de caja",
            "efectivo_esperado": "Efectivo esperado",
            "efectivo_contado": "Efectivo contado",
            "sobrante_faltante": "Diferencia",
            "nota": "Nota",
            "telegram_estado": "Telegram",
        }
        corte_display = cortes.sort_values("fecha_hora", ascending=False)[
            list(display_columns)
        ].rename(columns=display_columns)
        amount_columns = [
            "Inicio de caja",
            "Venta total",
            "Venta con terminal",
            "Venta con transferencias",
            "Gastos descontados de caja",
            "Efectivo esperado",
            "Efectivo contado",
            "Diferencia",
        ]
        st.dataframe(
            corte_display,
            width="stretch",
            hide_index=True,
            column_config={
                column: st.column_config.NumberColumn(column, format="$%.0f")
                for column in amount_columns
            },
        )

        retryable_telegram = cortes[
            cortes["telegram_estado"].astype(str).str.strip().str.casefold().isin(
                ["pendiente", "parcial"]
            )
        ]
        if not retryable_telegram.empty:
            st.subheader("Reintentar avisos de Telegram")
            for _, retry_cut in retryable_telegram.iterrows():
                cut_id = str(retry_cut["corte_id"])
                partial_delivery = (
                    str(retry_cut["telegram_estado"]).strip().casefold() == "parcial"
                )
                button_label = (
                    f"Reintentar solo fotos del {retry_cut['fecha_corte']}"
                    if partial_delivery
                    else f"Enviar corte del {retry_cut['fecha_corte']} a Telegram"
                )
                if st.button(
                    button_label,
                    key=f"retry_telegram_{cut_id}",
                ):
                    if partial_delivery:
                        photos_sent, message = send_cash_cut_photos_to_telegram(
                            retry_cut.to_dict()
                        )
                        if photos_sent:
                            status_saved, status_message = update_cash_cut_telegram_status(
                                cut_id,
                                "Enviado",
                                retry_cut.get("turno", FIRST_SHIFT),
                            )
                            status_type = "success" if status_saved else "warning"
                            if not status_saved:
                                message = f"{message} {status_message}"
                        else:
                            status_type = "warning"
                    else:
                        sent, message = send_cash_cut_to_telegram(retry_cut.to_dict())
                        if sent:
                            telegram_partial = (
                                "pero no se pudieron adjuntar" in message
                                or "no se pudieron buscar fotos" in message
                                or "Errores:" in message
                                or "parcial" in message.casefold()
                            )
                            status_saved, status_message = update_cash_cut_telegram_status(
                                cut_id,
                                "Parcial" if telegram_partial else "Enviado",
                                retry_cut.get("turno", FIRST_SHIFT),
                            )
                            status_type = "success" if status_saved else "warning"
                            if telegram_partial:
                                status_type = "warning"
                            if not status_saved:
                                message = f"{message} {status_message}"
                        else:
                            status_type = "error"
                    st.session_state["cash_cut_status"] = (status_type, message)
                    st.rerun()

        st.subheader("Eliminar corte")
        labels_by_id = {}
        for _, row in cortes.iterrows():
            colaborador = str(row["colaborador"]).strip()
            if not colaborador or colaborador.lower() == "nan":
                colaborador = "Sin colaborador"
            labels_by_id[str(row["corte_id"])] = (
                f"{row['fecha_corte']} | {row['turno']} | {colaborador} | "
                f"Venta {money_integer(row['venta_total'])}"
            )
        selected_corte_id = st.selectbox(
            "Corte del día a eliminar",
            options=list(labels_by_id),
            format_func=lambda corte_id: labels_by_id[corte_id],
            key="corte_a_eliminar",
        )
        confirm_delete = st.checkbox(
            "Confirmo eliminar este corte de la app y, si está sincronizado, de Google Sheets.",
            key=f"confirmar_eliminar_corte_{selected_corte_id}",
        )
        if st.button(
            "Eliminar corte",
            key="btn_eliminar_corte",
            disabled=not confirm_delete,
        ):
            deleted, message = delete_cash_cut(selected_corte_id)
            if deleted:
                st.session_state["cash_cut_status"] = ("success", message)
                st.rerun()
            else:
                st.error(message)

# =========================
# GESTION DE PEDIDOS
# =========================

def render_gestion_pedidos(empleado):
    st.markdown('<div class="section-title">Gestion de pedidos</div>', unsafe_allow_html=True)

    df = load_orders(include_cancelled=True)
    if df.empty:
        st.info("No hay pedidos.")
        return

    fecha = st.date_input("Fecha", value=today_cdmx())
    df_day = filter_orders_by_date(df, fecha, fecha)

    if df_day.empty:
        st.info("No hay pedidos en esta fecha.")
        return

    order_table = make_order_level_table(df_day)
    display = order_table.copy()
    display["monto"] = display["monto"].map(lambda x: money(x))

    # Asegurar columnas solicitadas visibles aunque vengan vacias
    for col in ["cancelado_por", "hora_cancelacion"]:
        if col not in display.columns:
            display[col] = ""

    st.dataframe(display, width="stretch", hide_index=True)

    pedidos = order_table["pedido_id"].tolist()
    selected = st.selectbox("Selecciona pedido para modificar", pedidos)

    if st.button("Modificar pedido seleccionado", width="stretch", type="primary"):
        open_edit_order_dialog(selected, empleado)

    st.caption("Tip: el popup permite cambiar datos generales, estado o cancelar. Para cambiar productos, lo más limpio es cancelar y recapturar el pedido.")

# =========================
# MERMAS
# =========================

def render_operacion(empleado):
    st.markdown('<div class="section-title">Mermas</div>', unsafe_allow_html=True)
    st.subheader("Registrar merma, sobrante o faltante")
    fecha_m = st.date_input("Fecha", value=today_cdmx(), key="fecha_merma")
    tipo = st.radio("Tipo", ["Merma", "Sobrante", "Faltante"], horizontal=True)
    producto = st.selectbox("Producto", WASTE_PRODUCTS, key="waste_product")
    producto_detalle = ""
    if producto == "Otro":
        producto_detalle = st.text_input("Especifica el producto", key="waste_product_detail")
    entry_columns = st.columns([2, 1, 1])
    unidad_default = WASTE_DEFAULT_UNITS.get(producto, "kg")
    unidad = entry_columns[1].selectbox(
        "Unidad",
        WASTE_UNITS,
        index=WASTE_UNITS.index(unidad_default),
        key=f"waste_unit_{producto}",
    )
    cantidad = entry_columns[2].number_input(
        "Cantidad",
        min_value=0,
        value=0,
        step=1,
        format="%d",
        key="waste_quantity",
    )
    nota = st.text_input("Nota", key="nota_merma")
    if st.button("Guardar registro", key="save_waste", width="stretch", type="primary"):
        if producto == "Otro" and not producto_detalle.strip():
            st.warning("Especifica el producto para guardar el registro.")
        elif cantidad <= 0:
            st.warning("La cantidad debe ser un entero mayor a cero.")
        else:
            selected_product = (
                f"Otro: {producto_detalle.strip()}" if producto == "Otro" else producto
            )
            add_waste(fecha_m, tipo, selected_product, cantidad, unidad, empleado, nota)
            st.success("Registro guardado.")

    st.subheader("Historial de mermas y sobrantes")
    waste = load_waste()
    if waste.empty:
        st.info("No hay registros.")
    else:
        st.dataframe(
            waste.sort_values("fecha_hora", ascending=False),
            width="stretch",
            hide_index=True,
        )

    st.subheader("Productos disponibles para registrar")
    st.dataframe(
        pd.DataFrame([
            {"producto": product, "unidad predeterminada": WASTE_DEFAULT_UNITS[product]}
            for product in WASTE_PRODUCTS
        ]),
        width="stretch",
        hide_index=True,
    )

def render_checador():
    st.markdown('<div class="section-title">Checador de entradas</div>', unsafe_allow_html=True)
    st.info(
        "Registra la entrada y la salida por separado. Puedes guardar la entrada aunque "
        "todavía no sepas a qué hora saldrá la persona."
    )
    members = load_team_members()
    if not members:
        st.error("Activa al menos un colaborador en Configuración > Equipo para usar el checador.")
        return
    attendance, read_error = load_attendance()
    if read_error:
        st.warning(
            f"No se pudo leer Google Sheets: {read_error} "
            "La copia local de Streamlit puede ser temporal."
        )
    if "attendance_status" in st.session_state:
        status_type, status_message = st.session_state.pop("attendance_status")
        getattr(st, status_type)(status_message)

    selected_date = st.date_input("Fecha de asistencia", value=today_cdmx(), key="attendance_date")
    collaborator = st.selectbox("Colaborador", members, key="attendance_member")
    existing = attendance[
        (attendance["fecha"] == selected_date)
        & (attendance["colaborador"].astype(str) == collaborator)
    ] if not attendance.empty else pd.DataFrame()
    existing_row = existing.iloc[-1] if not existing.empty else None
    entry_value = parse_time_value(
        existing_row["hora_entrada"] if existing_row is not None else "",
        time(8, 30),
    )
    exit_value = parse_time_value(
        existing_row["hora_salida"] if existing_row is not None else "",
        time(18, 0),
    )
    entry_column, exit_column = st.columns(2)
    with entry_column:
        st.subheader("Registrar hora de entrada")
        with st.form("form_checador_entrada"):
            hora_entrada = st.time_input(
                "Hora de entrada",
                value=entry_value,
                key=f"attendance_entry_{selected_date}_{collaborator}",
            )
            if st.form_submit_button("Guardar entrada", width="stretch", type="primary"):
                success, message = save_attendance_record(
                    selected_date,
                    collaborator,
                    "entrada",
                    hora_entrada,
                )
                st.session_state["attendance_status"] = (
                    "success" if success else "warning",
                    message,
                )
                st.rerun()
    with exit_column:
        st.subheader("Registrar hora de salida")
        with st.form("form_checador_salida"):
            hora_salida = st.time_input(
                "Hora de salida",
                value=exit_value,
                key=f"attendance_exit_{selected_date}_{collaborator}",
            )
            if st.form_submit_button("Guardar salida", width="stretch", type="primary"):
                success, message = save_attendance_record(
                    selected_date,
                    collaborator,
                    "salida",
                    hora_salida,
                )
                st.session_state["attendance_status"] = (
                    "success" if success else "warning",
                    message,
                )
                st.rerun()

    st.subheader("Asistencias registradas")
    attendance, read_error = load_attendance()
    if not attendance.empty:
        display = attendance.sort_values(["fecha", "colaborador"], ascending=[False, True])
        display = display.drop(columns=["registrado_por"], errors="ignore")
        st.dataframe(display, width="stretch", hide_index=True)
    else:
        st.info("No hay asistencias guardadas.")

def render_produccion(empleado):
    st.markdown('<div class="section-title">Producción</div>', unsafe_allow_html=True)
    st.info(
        "Registra cantidades enteras o decimales (por ejemplo, 0.5 kg). Los datos se sincronizan con "
        "la pestaña Produccion_Diaria del Google Sheet compartido."
    )
    production, read_error = load_production()
    if read_error:
        st.warning(
            f"No se pudo leer Google Sheets: {read_error} "
            "La copia local de Streamlit puede ser temporal."
        )
    if "production_status" in st.session_state:
        status_type, status_message = st.session_state.pop("production_status")
        getattr(st, status_type)(status_message)

    selected_date = st.date_input("Día de producción", value=today_cdmx(), key="production_date")
    current_day = production[production["fecha"] == selected_date] if not production.empty else production
    existing_values = (
        current_day.iloc[-1].to_dict() if not current_day.empty else {}
    )
    quantities = {}
    with st.form("form_produccion_diaria"):
        st.markdown("**Preparado** · **Cantidad** · **Unidad**")
        for index, item in enumerate(PRODUCTION_ITEMS):
            product = item["producto"]
            columns = st.columns([3, 1, 1])
            columns[0].write(product)
            stored_quantity = existing_values.get(production_column_for_item(item), 0)
            default_quantity = (
                0.0 if pd.isna(stored_quantity) or stored_quantity == ""
                else float(stored_quantity)
            )
            quantities[product] = columns[1].number_input(
                f"Cantidad de {product}",
                min_value=0.0,
                value=default_quantity,
                step=0.1,
                format="%.2f",
                key=f"production_quantity_{selected_date}_{index}",
                label_visibility="collapsed",
            )
            columns[2].write(item["unidad"])
        if st.form_submit_button("Guardar producción del día", width="stretch", type="primary"):
            success, message = save_production_day(selected_date, quantities, empleado)
            st.session_state["production_status"] = (
                "success" if success else "warning",
                message,
            )
            st.rerun()

    st.subheader("Historial de producción")
    production, read_error = load_production()
    if not production.empty:
        display = production.sort_values("fecha", ascending=False).reset_index(drop=True)
        column_config = {
            production_column_for_item(item): st.column_config.NumberColumn(
                production_column_for_item(item),
                min_value=0,
                step=0.1,
                format="%.2f",
            )
            for item in PRODUCTION_ITEMS
        }
        column_config.update({
            "fecha": st.column_config.DateColumn("Fecha"),
            "registrado_por": st.column_config.TextColumn("Registrado por"),
            "fecha_hora_registro": st.column_config.TextColumn("Registrado el"),
        })
        st.caption(
            "Edita las cantidades y guarda los cambios. Para eliminar un día, "
            "selecciónalo abajo y confirma; ambas acciones se sincronizan con Google Sheets."
        )
        edited_production = st.data_editor(
            display,
            key="production_history_editor",
            width="stretch",
            hide_index=True,
            num_rows="fixed",
            disabled=["fecha", "registrado_por", "fecha_hora_registro"],
            column_config=column_config,
        )
        if st.button(
            "Guardar cambios de producción",
            key="save_production_history",
            type="primary",
        ):
            success, message = save_production_history(display, edited_production)
            st.session_state["production_status"] = (
                "success" if success else "error",
                message,
            )
            st.session_state.pop("production_history_editor", None)
            st.rerun()

        st.subheader("Eliminar producción de un día")
        production_dates = [
            pd.to_datetime(value).date().isoformat()
            for value in display["fecha"].dropna()
        ]
        selected_production_date = st.selectbox(
            "Día de producción a eliminar",
            options=production_dates,
            format_func=lambda value: datetime.strptime(value, "%Y-%m-%d").strftime("%d/%m/%Y"),
            key="production_history_delete_date",
        )
        confirm_delete = st.checkbox(
            "Confirmo eliminar este registro de la app y de Google Sheets.",
            key=f"confirm_delete_production_{selected_production_date}",
        )
        if st.button(
            "Eliminar producción del día",
            key="delete_production_history",
            disabled=not confirm_delete,
        ):
            deleted, message = delete_production_day(selected_production_date)
            st.session_state["production_status"] = (
                "success" if deleted else "error",
                message,
            )
            if deleted:
                st.session_state.pop("production_history_editor", None)
                st.session_state.pop("production_history_delete_date", None)
                st.session_state.pop(f"confirm_delete_production_{selected_production_date}", None)
            st.rerun()
    else:
        st.info("No hay producción registrada.")

def render_inventario(empleado):
    st.markdown('<div class="section-title">Inventario</div>', unsafe_allow_html=True)
    st.info(
        "Registra cuánto hay de cada preparado al inicio y al final del día. "
        "Ambos momentos quedan en una fila por fecha en la hoja Inventario."
    )
    inventory, read_error = load_inventory()
    if read_error:
        st.warning(
            f"No se pudo leer Google Sheets: {read_error} "
            "La copia local de Streamlit puede ser temporal."
        )
    if "inventory_status" in st.session_state:
        status_type, status_message = st.session_state.pop("inventory_status")
        getattr(st, status_type)(status_message)

    selected_date = st.date_input(
        "Día del inventario",
        value=today_cdmx(),
        key="inventory_date",
    )
    selected_stage = st.selectbox(
        "Momento del inventario",
        options=INVENTORY_STAGES,
        key="inventory_stage",
    )
    current_day = inventory[inventory["fecha"] == selected_date] if not inventory.empty else inventory
    existing_values = current_day.iloc[-1].to_dict() if not current_day.empty else {}
    quantities = {}
    with st.form("form_inventario"):
        st.markdown("**Preparado** · **Cantidad** · **Unidad**")
        for index, item in enumerate(PRODUCTION_ITEMS):
            product = item["producto"]
            columns = st.columns([3, 1, 1])
            columns[0].write(product)
            stored_quantity = existing_values.get(
                inventory_column_for_item(item, selected_stage),
                0,
            )
            default_quantity = (
                0.0 if pd.isna(stored_quantity) or stored_quantity == ""
                else float(stored_quantity)
            )
            quantities[product] = columns[1].number_input(
                f"Inventario de {product}",
                min_value=0.0,
                value=default_quantity,
                step=0.1,
                format="%.2f",
                key=f"inventory_quantity_{selected_date}_{selected_stage}_{index}",
                label_visibility="collapsed",
            )
            columns[2].write(item["unidad"])
        if st.form_submit_button(
            f"Guardar inventario: {selected_stage.lower()}",
            width="stretch",
            type="primary",
        ):
            success, message = save_inventory_snapshot(
                selected_date,
                selected_stage,
                quantities,
                empleado,
            )
            st.session_state["inventory_status"] = (
                "success" if success else "warning",
                message,
            )
            st.rerun()

    st.subheader("Historial de inventario")
    inventory, read_error = load_inventory()
    if inventory.empty:
        st.info("No hay inventario registrado.")
        return

    display = inventory.sort_values("fecha", ascending=False).reset_index(drop=True)
    column_config = {
        column: st.column_config.NumberColumn(
            column,
            min_value=0,
            step=0.1,
            format="%.2f",
        )
        for column in INVENTORY_VALUE_COLUMNS
    }
    column_config.update({
        "fecha": st.column_config.DateColumn("Fecha"),
        "registrado_por": st.column_config.TextColumn("Registrado por"),
        "fecha_hora_registro": st.column_config.TextColumn("Actualizado el"),
    })
    st.caption(
        "Edita cantidades de inicio o cierre y guarda los cambios. "
        "Para eliminar un día, selecciónalo y confirma."
    )
    edited_inventory = st.data_editor(
        display,
        key="inventory_history_editor",
        width="stretch",
        hide_index=True,
        num_rows="fixed",
        disabled=["fecha", "registrado_por", "fecha_hora_registro"],
        column_config=column_config,
    )
    if st.button(
        "Guardar cambios de inventario",
        key="save_inventory_history",
        type="primary",
    ):
        success, message = save_inventory_history(display, edited_inventory)
        st.session_state["inventory_status"] = (
            "success" if success else "error",
            message,
        )
        st.session_state.pop("inventory_history_editor", None)
        st.rerun()

    st.subheader("Eliminar inventario de un día")
    inventory_dates = [
        pd.to_datetime(value).date().isoformat()
        for value in display["fecha"].dropna()
    ]
    selected_inventory_date = st.selectbox(
        "Día de inventario a eliminar",
        options=inventory_dates,
        format_func=lambda value: datetime.strptime(value, "%Y-%m-%d").strftime("%d/%m/%Y"),
        key="inventory_history_delete_date",
    )
    confirm_delete = st.checkbox(
        "Confirmo eliminar este registro de la app y de Google Sheets.",
        key=f"confirm_delete_inventory_{selected_inventory_date}",
    )
    if st.button(
        "Eliminar inventario del día",
        key="delete_inventory_history",
        disabled=not confirm_delete,
    ):
        deleted, message = delete_inventory_day(selected_inventory_date)
        st.session_state["inventory_status"] = (
            "success" if deleted else "error",
            message,
        )
        if deleted:
            st.session_state.pop("inventory_history_editor", None)
            st.session_state.pop("inventory_history_delete_date", None)
            st.session_state.pop(f"confirm_delete_inventory_{selected_inventory_date}", None)
        st.rerun()


# =========================
# REQUISICION DE COMPRAS
# =========================

def render_requisicion(empleado):
    st.markdown('<div class="section-title">Requisicion de compras</div>', unsafe_allow_html=True)
    st.caption("Lista para pedir material para mañana. Excluye mantenimiento y utensilios.")

    fecha_para_compra = st.date_input("Fecha para la compra/preparacion", value=today_cdmx() + timedelta(days=1))

    st.subheader("Capturar requisicion")
    st.write("Ajusta la medida de cada insumo. Deja en 0 lo que no se va a pedir.")

    edited = st.data_editor(
        pd.DataFrame(DEFAULT_REQUISITION_ITEMS),
        width="stretch",
        hide_index=True,
        num_rows="dynamic",
        column_config={
            "descripcion": st.column_config.TextColumn("Producto / insumo"),
            "gramaje": st.column_config.TextColumn("Gramaje / unidad"),
            "medida": st.column_config.NumberColumn("Medida a pedir", min_value=0, step=1),
        }
    )

    nota_general = st.text_area("Nota general de requisicion")

    if st.button("Guardar requisicion", width="stretch", type="primary"):
        rows = []
        now = now_cdmx()
        for _, r in edited.iterrows():
            medida = float(r.get("medida", 0) or 0)
            descripcion = str(r.get("descripcion", "")).strip()
            gramaje = str(r.get("gramaje", "")).strip()
            if descripcion and medida > 0:
                rows.append({
                    "fecha_hora": now.strftime("%Y-%m-%d %H:%M:%S"),
                    "fecha_requisicion": today_cdmx().strftime("%Y-%m-%d"),
                    "fecha_para_compra": fecha_para_compra.strftime("%Y-%m-%d"),
                    "empleado": empleado,
                    "descripcion": descripcion,
                    "gramaje": gramaje,
                    "medida": medida,
                    "nota": nota_general,
                })
        if rows:
            save_requisition_rows(rows)
            st.success("Requisicion guardada.")
        else:
            st.warning("No hay productos con medida mayor a 0.")

    st.divider()
    st.subheader("Historial de requisiciones")
    req = load_requisitions()
    if req.empty:
        st.info("No hay requisiciones guardadas.")
    else:
        st.dataframe(req.sort_values("fecha_hora", ascending=False), width="stretch", hide_index=True)
        st.download_button(
            "Descargar requisiciones CSV",
            data=req.to_csv(index=False, encoding="utf-8-sig"),
            file_name="requisiciones_compras.csv",
            mime="text/csv",
            width="stretch"
        )


# =========================
# COMPRAS DE PROVEEDORES
# =========================

def update_purchase_row_unit_default(row_id, epoch, unit_by_product):
    producto = st.session_state.get(f"compra_producto_{epoch}_{row_id}", "")
    unidad = unit_by_product.get(producto)
    if unidad:
        st.session_state[f"compra_unidad_{epoch}_{row_id}"] = unidad

def render_compras(empleado):
    st.markdown('<div class="section-title">Compras de proveedores</div>', unsafe_allow_html=True)
    st.caption("Registra todos los productos de un mismo ticket en una sola compra.")

    tab_reg, tab_evidencias, tab_hist, tab_dicc = st.tabs([
        "Registrar compra",
        "Evidencias",
        "Compras registradas",
        "Diccionario de productos",
    ])

    catalog_df = load_purchase_catalog(include_inactive=False)
    full_catalog_df = load_purchase_catalog(include_inactive=True)
    supplier_df = load_purchase_suppliers(include_inactive=True)
    active_supplier_names = supplier_df.loc[supplier_df["activo"], "proveedor"].tolist()
    supplier_options = active_supplier_names + [OTRO_PROVEEDOR]
    all_supplier_names = supplier_df["proveedor"].tolist() + [OTRO_PROVEEDOR]
    productos_lista = catalog_df["producto"].tolist()
    unit_by_product = {
        str(row["producto"]): str(row["unidad_default"]).strip()
        for _, row in catalog_df.iterrows()
        if str(row["unidad_default"]).strip()
    }
    unit_options = list(dict.fromkeys(
        UNIDADES_MEDIDA_COMPRAS
        + [
            str(unit).strip()
            for unit in full_catalog_df["unidad_default"].tolist()
            if str(unit).strip() and str(unit).strip() not in UNIDADES_MEDIDA_COMPRAS
        ]
    ))
    supplier_suggestion_options = list(dict.fromkeys(
        supplier_options
        + [
            str(supplier).strip()
            for supplier in full_catalog_df["proveedor_sugerido"].tolist()
            if str(supplier).strip() and str(supplier).strip() not in supplier_options
        ]
    ))
    default_supplier_suggestion = supplier_options[0]

    with tab_reg:
        st.subheader("Nueva compra a proveedor")
        c_top1, c_top2, c_top3, c_top4 = st.columns(4)
        with c_top1:
            fecha_compra = st.date_input("Fecha de compra", value=today_cdmx(), key="compra_fecha")
        with c_top2:
            turno_compra = st.selectbox(
                "Turno",
                options=shifts_for_date(fecha_compra),
                key=f"compra_turno_{fecha_compra.isoformat()}",
            )
        with c_top3:
            proveedor = st.selectbox("Proveedor", supplier_options, key="compra_proveedor")
        with c_top4:
            forma_pago = st.selectbox(
                "Origen del pago",
                ["Caja registradora", "Surtido"],
                key="compra_forma_pago",
            )

        proveedor_detalle = proveedor
        if proveedor == "Otro":
            proveedor_detalle = st.text_input(
                "Especifica el nombre del proveedor",
                placeholder="Nombre para este registro (no se agrega al diccionario de proveedores)",
                key="compra_proveedor_otro",
            )

        st.markdown("---")
        if "compra_form_rows" not in st.session_state:
            st.session_state.compra_form_rows = [0]
            st.session_state.compra_form_next_row = 1
            st.session_state.compra_form_epoch = 0

        epoch = st.session_state.compra_form_epoch
        row_inputs = []
        product_options = ["Selecciona un producto"] + productos_lista + ["Agregar producto nuevo..."]

        for row_id in st.session_state.compra_form_rows:
            product_key = f"compra_producto_{epoch}_{row_id}"
            unit_key = f"compra_unidad_{epoch}_{row_id}"
            quantity_key = f"compra_cantidad_{epoch}_{row_id}"
            price_key = f"compra_precio_total_{epoch}_{row_id}"
            note_key = f"compra_nota_{epoch}_{row_id}"
            if st.session_state.get(product_key) not in product_options:
                st.session_state[product_key] = product_options[0]
            if st.session_state.get(unit_key) not in unit_options:
                st.session_state[unit_key] = "kg"
            st.session_state.setdefault(quantity_key, 1)
            st.session_state.setdefault(price_key, "")
            st.session_state.setdefault(note_key, "")

            columns = st.columns([1.7, 1.05, 0.7, 1.0, 1.5, 0.35])
            with columns[0]:
                producto_sel = st.selectbox(
                    "Producto",
                    product_options,
                    key=product_key,
                    on_change=update_purchase_row_unit_default,
                    args=(row_id, epoch, unit_by_product),
                )
                producto_nuevo = ""
                if producto_sel == "Agregar producto nuevo...":
                    producto_nuevo = st.text_input(
                        "Nombre del producto nuevo",
                        key=f"compra_producto_nuevo_{epoch}_{row_id}",
                    )
                producto_final = producto_nuevo.strip() if producto_sel == "Agregar producto nuevo..." else (
                    "" if producto_sel == product_options[0] else producto_sel
                )
            with columns[1]:
                unidad_sel = st.selectbox("Unidad", unit_options, key=unit_key)
                unidad_otra = ""
                if unidad_sel == "otro":
                    unidad_otra = st.text_input(
                        "Especifica unidad",
                        key=f"compra_unidad_otra_{epoch}_{row_id}",
                    )
                unidad_final = unidad_otra.strip() if unidad_sel == "otro" else unidad_sel
            with columns[2]:
                cantidad = st.number_input(
                    "Cantidad",
                    min_value=1,
                    step=1,
                    format="%d",
                    key=quantity_key,
                )
            with columns[3]:
                precio_total = st.text_input(
                    "Costo total ($)",
                    key=price_key,
                    help="Escribe el total en pesos enteros, sin centavos.",
                    placeholder="Ej. 250",
                )
            with columns[4]:
                nota_compra = st.text_input("Nota", key=note_key)
            with columns[5]:
                st.write("")
                remove_row = st.button(
                    "−",
                    key=f"quitar_producto_{epoch}_{row_id}",
                    help="Quitar este producto",
                    disabled=len(st.session_state.compra_form_rows) == 1,
                )

            row_inputs.append({
                "row_id": row_id,
                "product_selected": producto_sel,
                "product": producto_final,
                "new_product": producto_sel == "Agregar producto nuevo...",
                "unit": unidad_final,
                "quantity": cantidad,
                "price": precio_total.strip(),
                "note": nota_compra,
            })
            if remove_row:
                st.session_state.compra_form_rows.remove(row_id)
                st.rerun()

        add_col, _ = st.columns([1, 3])
        with add_col:
            if st.button("Añadir nuevo producto", key=f"anadir_producto_{epoch}"):
                new_row_id = st.session_state.compra_form_next_row
                st.session_state.compra_form_next_row += 1
                st.session_state.compra_form_rows.append(new_row_id)
                st.rerun()

        if st.button("Guardar compra", type="primary", width="stretch", key=f"btn_guardar_compra_{epoch}"):
            errors = []
            items_to_save = []
            if proveedor == "Otro" and not str(proveedor_detalle).strip():
                errors.append("Especifica el nombre del proveedor.")

            for item in row_inputs:
                row_has_values = (
                    item["product_selected"] != product_options[0]
                    or item["price"] not in ("", "0")
                    or item["note"].strip()
                    or item["unit"] != "kg"
                    or item["quantity"] != 1
                )
                if not row_has_values:
                    continue
                if not item["product"]:
                    errors.append("Completa el producto en cada fila que tenga datos.")
                if not item["unit"]:
                    errors.append(f"Completa la unidad de {item['product'] or 'un producto'}.")
                if item["quantity"] <= 0 or int(item["quantity"]) != item["quantity"]:
                    errors.append(f"La cantidad de {item['product'] or 'un producto'} debe ser un entero mayor a cero.")
                if not item["price"].isdigit() or int(item["price"] or "0") <= 0:
                    errors.append(
                        f"El costo total de {item['product'] or 'un producto'} debe ser un entero mayor a cero."
                    )
                if item["product"]:
                    items_to_save.append(item)

            if not items_to_save:
                errors.append("Añade al menos un producto con cantidad y costo.")
            if errors:
                for error in errors:
                    st.warning(error)
            else:
                saved_rows = []
                sheets_errors = []
                ticket_id = f"TCK-{now_cdmx().strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:4].upper()}"
                for item in items_to_save:
                    if item["new_product"]:
                        add_item_to_purchase_catalog(
                            item["product"],
                            unidad_default=item["unit"],
                            proveedor_sugerido=proveedor if proveedor != "Otro" else "Otro",
                        )
                    row_saved, gs_ok, gs_msg = add_purchase(
                        fecha_compra=fecha_compra,
                        proveedor=proveedor,
                        proveedor_detalle=proveedor_detalle,
                        forma_pago=forma_pago,
                        producto=item["product"],
                        unidad_medida=item["unit"],
                        cantidad=item["quantity"],
                        precio_total=int(item["price"]),
                        colaborador=empleado,
                        nota=item["note"],
                        ticket_id=ticket_id,
                        turno=turno_compra,
                    )
                    saved_rows.append(row_saved)
                    if not gs_ok:
                        sheets_errors.append(gs_msg)

                total_saved = sum(row["precio_total"] for row in saved_rows)
                st.success(
                    f"Se guardaron {len(saved_rows)} productos del ticket de {proveedor_detalle} "
                    f"por {money(total_saved)} ({forma_pago})."
                )
                if sheets_errors:
                    st.warning(
                        "El respaldo local se guardó; algunos registros quedaron pendientes de Google Sheets. "
                        + " ".join(dict.fromkeys(sheets_errors))
                    )
                else:
                    st.toast("Sincronizado con Google Sheets", icon="✅")
                st.session_state.compra_form_epoch += 1
                st.session_state.compra_form_rows = [0]
                st.session_state.compra_form_next_row = 1
                st.rerun()

    with tab_evidencias:
        st.subheader("Tomar foto del ticket")
        st.caption(
            "Usa la cámara de la tablet. Las imágenes se guardan en Drive con el día de la compra "
            "y un número consecutivo."
        )
        st.markdown(
            f"[Abrir carpeta de evidencias](https://drive.google.com/drive/folders/"
            f"{PURCHASE_EVIDENCE_FOLDER_ID})"
        )
        fecha_evidencia = st.date_input(
            "Fecha de compra de los tickets",
            value=today_cdmx(),
            key="fecha_evidencia_compra",
        )
        turno_evidencia = st.selectbox(
            "Turno de las compras",
            options=shifts_for_date(fecha_evidencia),
            key=f"evidencia_turno_{fecha_evidencia.isoformat()}",
        )
        evidencia_slug = shift_evidence_slug(turno_evidencia)
        siguiente_key = (
            f"evidencia_siguiente_{fecha_evidencia.isoformat()}_{evidencia_slug}"
        )
        siguiente_numero = int(st.session_state.get(siguiente_key, 1))
        origen_foto = st.radio(
            "Origen de la foto",
            ["Tomar con cámara", "Seleccionar del dispositivo"],
            horizontal=True,
            key=f"evidencia_origen_{fecha_evidencia.isoformat()}_{evidencia_slug}",
        )
        if origen_foto == "Tomar con cámara":
            foto = st.camera_input(
                "Captura la imagen del ticket",
                key=(
                    f"evidencia_camera_{fecha_evidencia.isoformat()}_"
                    f"{evidencia_slug}_{siguiente_numero}"
                ),
                resolution="1080p",
            )
        else:
            foto = st.file_uploader(
                "Selecciona la imagen del ticket",
                type=["jpg", "jpeg", "png", "webp"],
                key=(
                    f"evidencia_archivo_{fecha_evidencia.isoformat()}_"
                    f"{evidencia_slug}_{siguiente_numero}"
                ),
            )
        if foto is not None:
            st.image(foto, caption="Vista previa del ticket", width=400)
            if st.button(
                "Subir imagen a Drive",
                type="primary",
                width="stretch",
                key=(
                    f"subir_evidencia_{fecha_evidencia.isoformat()}_"
                    f"{evidencia_slug}_{siguiente_numero}"
                ),
            ):
                uploaded, upload_message = upload_purchase_evidence(
                    foto,
                    fecha_evidencia,
                    turno_evidencia,
                )
                if uploaded:
                    st.session_state[siguiente_key] = siguiente_numero + 1
                    st.success(upload_message)
                    st.rerun()
                else:
                    st.error(upload_message)
        else:
            if origen_foto == "Tomar con cámara":
                st.info("Toma la foto desde este dispositivo; podrás revisar la imagen antes de subirla.")
            else:
                st.info("Selecciona una foto guardada en este dispositivo para revisarla antes de subirla.")

    with tab_hist:
        st.subheader("Historial de compras")
        df_p = load_purchases()
        if df_p.empty:
            st.info("Todavía no hay compras registradas.")
            st.caption("Los gráficos aparecerán cuando haya registros.")
        else:
            valid_dates = [value for value in df_p["fecha_compra"].dropna().tolist() if isinstance(value, date)]
            min_purchase_date = min(valid_dates) if valid_dates else today_cdmx()
            max_purchase_date = max(valid_dates) if valid_dates else today_cdmx()
            f1, f2, f3 = st.columns([1, 1, 1])
            with f1:
                filtro_fecha = st.selectbox(
                    "Periodo",
                    ["Hoy", "Últimos 7 días", "Este mes", "Todas", "Fechas específicas"],
                    key="filtro_compras_periodo",
                )
            with f2:
                prov_opts = ["Todos"] + sorted(df_p["proveedor_detalle"].dropna().astype(str).unique().tolist())
                filtro_prov = st.selectbox("Proveedor", prov_opts, key="filtro_compras_prov")
            with f3:
                st.write("")
                if st.button("Sincronizar pendientes a Google Sheets", width="stretch", key="btn_sync_gsheets"):
                    cnt, sync_msg = sync_pending_purchases_to_gsheets()
                    if cnt > 0:
                        st.success(sync_msg)
                        st.rerun()
                    else:
                        st.info(sync_msg)

            hoy = today_cdmx()
            if filtro_fecha == "Hoy":
                fecha_inicio, fecha_fin = hoy, hoy
            elif filtro_fecha == "Últimos 7 días":
                fecha_inicio, fecha_fin = hoy - timedelta(days=6), hoy
            elif filtro_fecha == "Este mes":
                fecha_inicio, fecha_fin = hoy.replace(day=1), hoy
            elif filtro_fecha == "Todas":
                fecha_inicio, fecha_fin = min_purchase_date, max(max_purchase_date, hoy)
            else:
                selected_range = st.date_input(
                    "Rango de fechas",
                    value=(min_purchase_date, max_purchase_date),
                    key="filtro_compras_rango",
                )
                if not isinstance(selected_range, (tuple, list)) or len(selected_range) != 2:
                    st.info("Selecciona una fecha de inicio y una de fin.")
                    st.stop()
                fecha_inicio, fecha_fin = selected_range

            if fecha_inicio > fecha_fin:
                st.warning("La fecha de inicio debe ser anterior o igual a la fecha de fin.")
                st.stop()

            date_mask = df_p["fecha_compra"].apply(
                lambda value: pd.notna(value) and fecha_inicio <= value <= fecha_fin
            )
            df_view = df_p[date_mask].copy()
            if filtro_prov != "Todos":
                df_view = df_view[df_view["proveedor_detalle"].astype(str) == filtro_prov]

            if "purchase_table_status" in st.session_state:
                status_type, status_message = st.session_state.pop("purchase_table_status")
                getattr(st, status_type)(status_message)

            st.subheader("Resumen por proveedor")
            summary_df = df_view.copy()
            ticket_ids = summary_df["ticket_id"].fillna("").astype(str).str.strip()
            fallback_ids = summary_df["compra_id"].fillna("").astype(str).str.strip()
            summary_df["ticket_resumen"] = ticket_ids.where(ticket_ids.ne(""), fallback_ids)
            supplier_summary = (
                summary_df.groupby("proveedor_detalle", as_index=False)
                .agg(
                    tickets=("ticket_resumen", "nunique"),
                    total=("precio_total", "sum"),
                    productos_distintos=("producto", "nunique"),
                )
                .rename(columns={
                    "proveedor_detalle": "Proveedor",
                    "tickets": "Tickets",
                    "total": "Total",
                    "productos_distintos": "Productos distintos",
                })
                .sort_values("Total", ascending=False)
            )
            st.dataframe(
                supplier_summary,
                width="stretch",
                hide_index=True,
                column_config={
                    "Total": st.column_config.NumberColumn("Total", format="$%.0f"),
                    "Tickets": st.column_config.NumberColumn("Tickets", format="%d"),
                    "Productos distintos": st.column_config.NumberColumn("Productos distintos", format="%d"),
                },
            )
            if (summary_df["ticket_id"].fillna("").astype(str).str.strip() == "").any():
                st.caption(
                    "Los registros antiguos sin identificador de ticket se cuentan individualmente."
                )

            m1, m2, m3 = st.columns(3)
            m1.metric("Registros mostrados", len(df_view))
            m2.metric("Gasto total en compras", money(df_view["precio_total"].sum()))
            pendientes = int((df_p["sincronizado_gsheets"].astype(str).str.lower() != "si").sum())
            m3.metric("Pendientes Google Sheets", pendientes)

            if df_view.empty:
                st.info("No hay compras para los filtros seleccionados.")
            else:
                st.subheader("Análisis del periodo")
                supplier_totals = (
                    df_view.groupby("proveedor_detalle", as_index=False)["precio_total"]
                    .sum()
                    .rename(columns={"proveedor_detalle": "Proveedor", "precio_total": "Total"})
                    .sort_values("Total", ascending=False)
                )
                product_totals = (
                    df_view.groupby("producto", as_index=False)["precio_total"]
                    .sum()
                    .rename(columns={"producto": "Producto", "precio_total": "Total"})
                    .nlargest(10, "Total")
                )
                chart_col1, chart_col2 = st.columns(2)
                with chart_col1:
                    st.caption("Gasto por proveedor")
                    st.bar_chart(supplier_totals, x="Proveedor", y="Total")
                with chart_col2:
                    st.caption("Top 10 productos por costo total")
                    st.bar_chart(product_totals, x="Producto", y="Total")

                period_days = (fecha_fin - fecha_inicio).days + 1
                chart_data = df_view[["fecha_compra", "precio_total"]].copy()
                chart_data = chart_data[
                    (chart_data["fecha_compra"] >= fecha_inicio)
                    & (chart_data["fecha_compra"] <= fecha_fin)
                ]
                if period_days >= 14:
                    chart_start = max(fecha_inicio, fecha_fin - timedelta(days=27))
                    chart_data = chart_data[chart_data["fecha_compra"] >= chart_start].copy()
                    chart_data["semana_inicio"] = chart_data["fecha_compra"].apply(
                        lambda value: value - timedelta(days=value.weekday())
                    )
                    last_week = fecha_fin - timedelta(days=fecha_fin.weekday())
                    week_starts = [last_week - timedelta(weeks=offset) for offset in range(3, -1, -1)]
                    weekly_totals = (
                        chart_data.groupby("semana_inicio")["precio_total"]
                        .sum()
                        .reindex(week_starts, fill_value=0)
                        .reset_index()
                    )
                    weekly_totals.columns = ["Semana", "Total"]
                    weekly_totals["Semana"] = weekly_totals["Semana"].apply(
                        lambda value: value.strftime("%d/%m")
                    )
                    st.caption("Compras por semana (últimas 4 semanas del periodo)")
                    st.bar_chart(weekly_totals, x="Semana", y="Total")
                else:
                    daily_totals = (
                        chart_data.groupby("fecha_compra")["precio_total"]
                        .sum()
                        .reindex(pd.date_range(fecha_inicio, fecha_fin, freq="D").date, fill_value=0)
                        .rename_axis("Fecha")
                        .reset_index()
                    )
                    daily_totals["Fecha"] = daily_totals["Fecha"].apply(
                        lambda value: value.strftime("%d/%m")
                    )
                    daily_totals.columns = ["Fecha", "Total"]
                    st.caption("Compras por día")
                    st.bar_chart(daily_totals, x="Fecha", y="Total")

            df_show = df_view.sort_values("fecha_hora_registro", ascending=False).copy()
            st.caption(
                "Edita las celdas o elimina filas desde el menú de cada renglón; después pulsa Guardar cambios. "
                "Los cambios sincronizados también se reflejan en Google Sheets."
            )
            editable_columns = [
                "fecha_compra",
                "turno",
                "proveedor",
                "proveedor_detalle",
                "forma_pago",
                "producto",
                "categoria",
                "unidad_medida",
                "cantidad",
                "precio_total",
                "colaborador",
                "nota",
            ]
            display_columns = [
                "compra_id",
                "fecha_hora_registro",
                *editable_columns,
                "costo_unitario",
                "registrado_por",
                "sincronizado_gsheets",
            ]
            df_editable = df_show[display_columns].reset_index(drop=True).copy()
            for column in [
                "compra_id", "fecha_hora_registro", "proveedor", "proveedor_detalle",
                "forma_pago", "producto", "categoria", "unidad_medida", "turno", "colaborador", "nota",
                "registrado_por", "sincronizado_gsheets",
            ]:
                df_editable[column] = df_editable[column].astype("string").fillna("")
            collaborator_options = list(dict.fromkeys(
                load_team_members() + df_show["colaborador"].dropna().astype(str).tolist()
            ))
            st.data_editor(
                df_editable,
                width="stretch",
                hide_index=True,
                num_rows="dynamic",
                disabled=[
                    "compra_id",
                    "fecha_hora_registro",
                    "costo_unitario",
                    "registrado_por",
                    "sincronizado_gsheets",
                    "categoria",
                ],
                column_config={
                    "compra_id": st.column_config.TextColumn("ID"),
                    "fecha_hora_registro": st.column_config.TextColumn("Registrado el"),
                    "fecha_compra": st.column_config.DateColumn("Fecha compra", required=True),
                    "turno": st.column_config.SelectboxColumn(
                        "Turno",
                        options=[FIRST_SHIFT, SECOND_SHIFT],
                        required=True,
                    ),
                    "proveedor": st.column_config.SelectboxColumn(
                        "Proveedor",
                        options=list(dict.fromkeys(
                            all_supplier_names + df_show["proveedor"].dropna().astype(str).tolist()
                        )),
                        required=True,
                    ),
                    "proveedor_detalle": st.column_config.TextColumn("Nombre del proveedor"),
                    "forma_pago": st.column_config.SelectboxColumn(
                        "Origen del pago",
                        options=["Caja registradora", "Surtido"],
                        required=True,
                    ),
                    "producto": st.column_config.TextColumn("Producto", required=True),
                    "categoria": st.column_config.TextColumn("Categoría"),
                    "unidad_medida": st.column_config.TextColumn("Unidad", required=True),
                    "cantidad": st.column_config.NumberColumn(
                        "Cantidad",
                        min_value=1,
                        step=1,
                        format="%d",
                        required=True,
                    ),
                    "precio_total": st.column_config.NumberColumn(
                        "Costo total",
                        min_value=1,
                        step=1,
                        format="$%.0f",
                        required=True,
                    ),
                    "colaborador": st.column_config.SelectboxColumn(
                        "Colaborador",
                        options=collaborator_options,
                        required=True,
                    ),
                    "costo_unitario": st.column_config.NumberColumn(
                        "Costo unitario",
                        format="$%.2f",
                    ),
                    "registrado_por": st.column_config.TextColumn("Registrado por"),
                    "sincronizado_gsheets": st.column_config.TextColumn("En Google Sheets"),
                    "nota": st.column_config.TextColumn("Nota"),
                },
                key="editor_compras_registradas",
            )
            if st.button("Guardar cambios", type="primary", key="btn_guardar_edicion_compras"):
                editor_changes = st.session_state.get("editor_compras_registradas", {})
                ok, message = apply_purchase_table_changes(
                    df_show.reset_index(drop=True),
                    editor_changes,
                )
                st.session_state["purchase_table_status"] = ("success" if ok else "error", message)
                st.session_state.pop("editor_compras_registradas", None)
                st.rerun()

            st.download_button(
                "Descargar compras CSV",
                data=df_show.to_csv(index=False, encoding="utf-8-sig"),
                file_name="compras_proveedores.csv",
                mime="text/csv",
                width="stretch",
            )

    with tab_dicc:
        st.subheader("Diccionario estándar de productos")
        if "purchase_category_sync_status" in st.session_state:
            status_type, status_message = st.session_state.pop("purchase_category_sync_status")
            getattr(st, status_type)(status_message)
        st.caption(
            "La categoría sirve para analizar gastos. Al guardar, la app actualiza las compras "
            "históricas locales y las filas correspondientes de Google Sheets."
        )
        edited_cat = st.data_editor(
            full_catalog_df,
            width="stretch",
            hide_index=True,
            num_rows="dynamic",
            column_config={
                "producto": st.column_config.TextColumn("Nombre estándar del producto", required=True),
                "categoria": st.column_config.SelectboxColumn(
                    "Categoría",
                    options=CATEGORIAS_COMPRAS,
                    required=True,
                ),
                "unidad_default": st.column_config.SelectboxColumn("Unidad habitual", options=unit_options, default="kg"),
                "proveedor_sugerido": st.column_config.SelectboxColumn(
                    "Proveedor habitual",
                    options=supplier_suggestion_options,
                    default=default_supplier_suggestion,
                ),
                "activo": st.column_config.CheckboxColumn("Activo", default=True),
            },
            key="editor_catalogo_compras",
        )
        if st.button("Guardar cambios del diccionario", type="primary", width="stretch", key="btn_save_catalogo"):
            save_purchase_catalog(edited_cat)
            _, sheet_ok, sheet_count, sheet_error = update_purchase_category_history()
            status_message = (
                f"Diccionario guardado y categorías locales sincronizadas; "
                f"{sheet_count} filas de Google Sheets actualizadas."
                if sheet_ok
                else f"Diccionario guardado y categorías locales sincronizadas. "
                f"No se pudo actualizar Google Sheets: {sheet_error}"
            )
            st.session_state["purchase_category_sync_status"] = (
                "success" if sheet_ok else "warning",
                status_message,
            )
            st.rerun()

        st.divider()
        st.subheader("Diccionario de proveedores")
        st.caption(
            "Agrega o elimina filas, o desmarca Activo para ocultar un proveedor del selector; "
            "pulsa Guardar cambios de proveedores para aplicar los cambios. "
            f"{OTRO_PROVEEDOR} es una opción especial y se captura por separado."
        )
        edited_suppliers = st.data_editor(
            supplier_df,
            width="stretch",
            hide_index=True,
            num_rows="dynamic",
            column_config={
                "proveedor": st.column_config.TextColumn("Nombre del proveedor", required=True),
                "activo": st.column_config.CheckboxColumn("Activo", default=True),
            },
            key="editor_catalogo_proveedores_compras",
        )
        if st.button(
            "Guardar cambios de proveedores",
            type="primary",
            width="stretch",
            key="btn_save_catalogo_proveedores",
        ):
            saved, message = save_purchase_suppliers(edited_suppliers)
            if saved:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

# =========================
# CONFIGURACION FASE 0
# =========================


def costing_default_ingredient_rows(record, ingredient_options):
    if record is None:
        return [{"Ingrediente": "", "Cantidad": 0.0}], 0
    saved_ingredients = json.loads(record.get("ingredientes_json", "[]") or "[]")
    labels_by_source = {
        (option["source_type"], option["source_name"], option["unit"]): label
        for label, option in ingredient_options.items()
    }
    rows = []
    unavailable = 0
    for item in saved_ingredients:
        label = labels_by_source.get((
            item.get("origen"),
            item.get("ingrediente"),
            item.get("unidad"),
        ))
        if label is None:
            unavailable += 1
            continue
        rows.append({"Ingrediente": label, "Cantidad": item.get("cantidad", 0.0)})
    if not rows:
        rows = [{"Ingrediente": "", "Cantidad": 0.0}]
    return rows, unavailable

def render_costing_history(history, tipo, categoria, producto, key):
    matching = history[
        history["tipo"].astype(str).eq(tipo)
        & history["categoria"].astype(str).eq(categoria)
        & history["producto"].astype(str).eq(producto)
    ].copy()
    if matching.empty:
        st.info("Todavía no hay capturas históricas para este costeo.")
        return
    matching["fecha_registro"] = pd.to_datetime(
        matching["fecha_registro"], errors="coerce"
    )
    matching = matching.sort_values("fecha_registro", ascending=False)
    display_columns = [
        "fecha_registro",
        "rendimiento",
        "unidad_rendimiento",
        "costo_total",
        "costo_unitario",
    ]
    rename_columns = {
        "fecha_registro": "Fecha y hora",
        "rendimiento": "Rendimiento",
        "unidad_rendimiento": "Unidad",
        "costo_total": "Costo total",
        "costo_unitario": "Costo por unidad",
    }
    if tipo == "producto_final":
        matching["utilidad_bruta"] = matching["precio_venta"] - matching["costo_unitario"]
        matching["margen_bruto"] = matching.apply(
            lambda row: row["utilidad_bruta"] / row["precio_venta"]
            if pd.notna(row["precio_venta"]) and row["precio_venta"] > 0
            else None,
            axis=1,
        )
        display_columns.extend(["precio_venta", "utilidad_bruta", "margen_bruto"])
        rename_columns.update({
            "precio_venta": "Precio de venta",
            "utilidad_bruta": "Utilidad bruta",
            "margen_bruto": "Margen bruto",
        })
    st.dataframe(
        matching[display_columns].rename(columns=rename_columns),
        width="stretch",
        hide_index=True,
        column_config={
            "Fecha y hora": st.column_config.DatetimeColumn("Fecha y hora", format="DD/MM/YYYY HH:mm"),
            "Rendimiento": st.column_config.NumberColumn("Rendimiento", format="%.3f"),
            "Costo total": st.column_config.NumberColumn("Costo total", format="$%.2f"),
            "Costo por unidad": st.column_config.NumberColumn("Costo por unidad", format="$%.4f"),
            "Precio de venta": st.column_config.NumberColumn("Precio de venta", format="$%.2f"),
            "Utilidad bruta": st.column_config.NumberColumn("Utilidad bruta", format="$%.2f"),
            "Margen bruto": st.column_config.NumberColumn("Margen bruto", format="%.1%"),
        },
    )
    ingredient_history = []
    for _, snapshot in matching.iterrows():
        for ingredient in json.loads(snapshot["ingredientes_json"] or "[]"):
            ingredient_history.append({
                "Fecha y hora": snapshot["fecha_registro"],
                "Ingrediente": ingredient.get("ingrediente", ""),
                "Cantidad": ingredient.get("cantidad", 0),
                "Unidad": ingredient.get("unidad", ""),
                "Costo unitario": ingredient.get("costo_unitario", 0),
                "Costo ingrediente": ingredient.get("costo_total", 0),
            })
    if ingredient_history:
        with st.expander("Ver ingredientes y costos de cada captura"):
            st.dataframe(
                pd.DataFrame(ingredient_history),
                width="stretch",
                hide_index=True,
                column_config={
                    "Cantidad": st.column_config.NumberColumn("Cantidad", format="%.4f"),
                    "Costo unitario": st.column_config.NumberColumn("Costo unitario", format="$%.4f"),
                    "Costo ingrediente": st.column_config.NumberColumn("Costo ingrediente", format="$%.2f"),
                },
            )

def render_costing_editor(
    tipo,
    categoria,
    producto,
    unidad_default,
    ingredient_options,
    history,
    key,
    precio_venta_sugerido=0.0,
):
    record = latest_recipe_cost_record(history, tipo, categoria, producto)
    rows, unavailable = costing_default_ingredient_rows(record, ingredient_options)
    if unavailable:
        st.warning(
            f"{unavailable} ingrediente(s) de la última captura ya no están disponibles "
            "en las compras o preparaciones actuales; vuelve a seleccionarlos."
        )
    if not ingredient_options:
        st.info(
            "Registra compras de insumos primero. Para productos finales, guarda también "
            "al menos un costeo de receta para poder usar preparados como ingredientes."
        )
    if ingredient_options:
        st.caption(
            "El costo usa la compra más reciente registrada. La cantidad de cada ingrediente "
            "se captura en la unidad indicada; no se convierten unidades automáticamente."
        )
    yield_default = 1.0
    unit_default_value = unidad_default
    precio_venta = float(precio_venta_sugerido or 0)
    if record is not None:
        stored_yield = pd.to_numeric(record.get("rendimiento"), errors="coerce")
        if not pd.isna(stored_yield) and stored_yield > 0:
            yield_default = float(stored_yield)
        stored_unit = str(record.get("unidad_rendimiento", "")).strip()
        if stored_unit:
            unit_default_value = stored_unit
        stored_price = pd.to_numeric(record.get("precio_venta"), errors="coerce")
        if not pd.isna(stored_price) and stored_price > 0:
            precio_venta = float(stored_price)
    input_columns = st.columns(3 if tipo == "producto_final" else 2)
    yield_col, unit_col = input_columns[:2]
    with yield_col:
        rendimiento = st.number_input(
            "Rendimiento del producto final",
            min_value=0.001,
            value=yield_default,
            step=0.1,
            format="%.3f",
            key=f"costeo_rendimiento_{key}",
            help="En recetas, captura el peso o volumen que obtuviste. En productos finales, las piezas o porciones elaboradas.",
        )
    allowed_units = ["kg", "litro", "pieza", "porción"]
    if unit_default_value not in allowed_units:
        allowed_units.append(unit_default_value)
    with unit_col:
        unidad_rendimiento = st.selectbox(
            "Unidad del rendimiento",
            allowed_units,
            index=allowed_units.index(unit_default_value),
            key=f"costeo_unidad_{key}",
        )
    if tipo == "producto_final":
        with input_columns[2]:
            precio_venta = st.number_input(
                "Precio de venta por unidad",
                min_value=0.0,
                value=precio_venta,
                step=1.0,
                format="%.2f",
                key=f"costeo_precio_venta_{key}",
            )

    ingredient_labels = [""] + list(ingredient_options)
    ingredient_df = st.data_editor(
        pd.DataFrame(rows),
        width="stretch",
        hide_index=True,
        num_rows="dynamic",
        key=f"costeo_ingredientes_{key}",
        column_config={
            "Ingrediente": st.column_config.SelectboxColumn(
                "Ingrediente",
                options=ingredient_labels,
                required=False,
            ),
            "Cantidad": st.column_config.NumberColumn(
                "Cantidad",
                min_value=0.0,
                step=0.1,
                format="%.4f",
                required=False,
            ),
        },
    )
    ingredients, total_cost, errors = calculate_recipe_cost(
        ingredient_df, ingredient_options
    )
    if ingredients and not errors:
        if tipo == "producto_final":
            result_col1, result_col2, result_col3, result_col4 = st.columns(4)
            result_col1.metric("Costo total del lote", money(total_cost))
            unit_cost = total_cost / rendimiento
            result_col2.metric(f"Costo por {unidad_rendimiento}", money(unit_cost))
            result_col3.metric("Precio de venta", money(precio_venta))
            profit = precio_venta - unit_cost
            margin = profit / precio_venta if precio_venta > 0 else 0
            result_col4.metric(
                "Utilidad bruta / margen",
                f"{money(profit)} / {margin:.1%}" if precio_venta > 0 else "Captura precio",
            )
        else:
            result_col1, result_col2 = st.columns(2)
            result_col1.metric("Costo total del lote", money(total_cost))
            result_col2.metric(
                f"Costo por {unidad_rendimiento}",
                money(total_cost / rendimiento),
            )
    if st.button(
        "Guardar costeo e histórico",
        type="primary",
        key=f"costeo_guardar_{key}",
        disabled=not ingredient_options,
    ):
        if errors:
            for error in dict.fromkeys(errors):
                st.warning(error)
        elif rendimiento <= 0:
            st.warning("El rendimiento debe ser mayor que cero.")
        else:
            _, sync_error = save_recipe_cost_snapshot(
                tipo,
                categoria,
                producto,
                rendimiento,
                unidad_rendimiento,
                ingredients,
                total_cost,
                history,
                precio_venta,
            )
            if sync_error:
                st.warning(
                    "El costeo se guardó localmente, pero no se pudo sincronizar con Google Sheets. "
                    + sync_error
                )
            else:
                st.success("Costeo guardado localmente y en Google Sheets.")
            st.rerun()
    st.subheader("Histórico de costos y formulación")
    render_costing_history(history, tipo, categoria, producto, key)

def render_costeo_recetas(purchases, history):
    st.subheader("Costeo de recetas")
    st.caption(
        "Registra las cantidades usadas y el peso final obtenido para calcular el costo por kg, "
        "litro, pieza o porción. Los nombres base se pueden costear varias veces."
    )
    ingredient_options = costing_ingredient_options(purchases, history)
    recipe = st.selectbox(
        "Guiso o preparado",
        RECIPES_TO_COST,
        key="costeo_receta_seleccionada",
    )
    render_costing_editor(
        "receta",
        "Preparados",
        recipe,
        "kg",
        ingredient_options,
        history,
        f"receta_{slug(recipe)}",
    )

def render_costeo_productos_finales(purchases, history):
    st.subheader("Costeo de productos finales")
    st.caption(
        "Selecciona ingredientes comprados o preparados ya costeados. Puedes agregar variantes "
        "con el nombre que usan en el menú. Cada tabla resume el último costeo y conserva el "
        "precio configurado en el catálogo como sugerencia; los rendimientos se expresan en piezas o porciones."
    )
    ingredient_options = costing_ingredient_options(
        purchases, history, include_preparations=True
    )
    menu_prices = costing_menu_prices()
    for index, (category, config) in enumerate(COSTING_PRODUCT_GROUPS.items()):
        with st.expander(category, expanded=index == 0):
            render_costing_final_table(category, config, history, menu_prices)
            st.markdown("#### Actualizar costeo")
            existing_names = history.loc[
                history["tipo"].astype(str).eq("producto_final")
                & history["categoria"].astype(str).eq(category),
                "producto",
            ].dropna().astype(str).tolist()
            names = list(dict.fromkeys(config["products"] + existing_names))
            add_custom_option = "Agregar otro producto..."
            selected = st.selectbox(
                "Producto",
                names + [add_custom_option],
                key=f"costeo_producto_seleccion_{slug(category)}",
            )
            product = selected
            if selected == add_custom_option:
                product = st.text_input(
                    "Nombre del producto",
                    key=f"costeo_producto_nuevo_{slug(category)}",
                ).strip()
            if not product:
                st.info("Escribe el nombre del producto para capturar su costo.")
                continue
            render_costing_editor(
                "producto_final",
                category,
                product,
                config["unit"],
                ingredient_options,
                history,
                f"final_{slug(category)}_{slug(product)}",
                costing_suggested_sale_price(product, menu_prices),
            )

def render_costeo():
    st.markdown('<div class="section-title">Costeo de recetas y productos</div>', unsafe_allow_html=True)
    st.caption(
        "El historial se conserva en el respaldo local y se sincroniza en las pestañas "
        "Costeo_Recetas y Costeo_Productos_Finales del Google Sheet compartido."
    )
    st.markdown(f"[Abrir Google Sheet de costeos]({COSTING_SHEET_URL})")
    history, sheet_error = load_recipe_cost_history()
    if sheet_error:
        st.warning(
            "No se pudo leer o sincronizar todo el historial de Google Sheets; se conserva "
            "y muestra el respaldo local. Verifica que la cuenta de servicio tenga permiso "
            "de Editor en el spreadsheet. " + sheet_error
        )
    purchases, purchases_error = load_purchase_analytics_data()
    if purchases_error:
        st.warning(
            "No se pudieron cargar todas las compras registradas; el costeo usará el respaldo local disponible. "
            + purchases_error
        )
    tab_recetas, tab_productos = st.tabs([
        "Costeo de recetas",
        "Costeo de productos finales",
    ])
    with tab_recetas:
        render_costeo_recetas(purchases, history)
    with tab_productos:
        render_costeo_productos_finales(purchases, history)

@st.dialog("Nuevo producto")
def open_new_product_dialog():
    st.subheader("Agregar producto")

    nombre = st.text_input("Nombre del producto")
    categoria = st.text_input("Categoria", value="GENERAL")
    precio = st.number_input("Precio base", min_value=0.0, value=0.0, step=1.0)
    costo_produccion = st.number_input(
        "Costo de producción",
        min_value=0.0,
        value=float(precio) * 0.5,
        step=1.0,
        help="Se propone inicialmente como 50% del precio. Puedes ajustarlo.",
    )
    tipo = st.selectbox(
        "Tipo",
        ["simple", "agua", "refresco", "bolis", "combo", "flauta_individual", "pedido_flautas"]
    )
    icono = st.text_input("Icono", value="🍽️")
    image_url = st.text_input("URL de imagen opcional")
    activo = st.checkbox("Activo", value=True)

    if st.button("Crear producto", width="stretch", type="primary"):
        if not nombre.strip():
            st.warning("Escribe el nombre del producto.")
        else:
            pid = slug(nombre)
            producto = {
                "producto_id": pid,
                "nombre": nombre.strip(),
                "categoria": categoria.strip().upper() if categoria.strip() else "GENERAL",
                "precio": float(precio),
                "costo_produccion": float(costo_produccion),
                "tipo": tipo,
                "icono": icono.strip() if icono.strip() else "🍽️",
                "image_url": image_url.strip(),
                "requiere_modificador": tipo in ["agua", "refresco", "bolis", "combo", "flauta_individual", "pedido_flautas"],
                "precio_variable": tipo in ["refresco", "pedido_flautas"],
                "activo": activo,
            }
            upsert_product(producto)

            default_variants = create_default_variant_rows(pid, tipo)
            if default_variants:
                save_product_variants(pid, pd.DataFrame(default_variants))

            st.session_state.config_selected_product_id = pid
            st.success("Producto creado.")
            st.rerun()


def render_configuracion():
    st.markdown('<div class="section-title">Configuracion</div>', unsafe_allow_html=True)
    st.caption("Fase 0: aqui puedes administrar productos y equipo con una vista mas parecida a Kyte.")

    tab_productos, tab_equipo = st.tabs(["Productos", "Equipo"])

    with tab_productos:
        header1, header2 = st.columns([3,1])
        with header1:
            search = st.text_input("Buscar producto", placeholder="Item o codigo")
        with header2:
            if st.button("+ Nuevo producto", width="stretch", type="primary"):
                open_new_product_dialog()

        productos = load_products(include_inactive=True)
        productos_df = pd.DataFrame(productos)
        if productos_df.empty:
            st.info("No hay productos cargados.")
        else:
            if search.strip():
                mask = productos_df["nombre"].astype(str).str.contains(search, case=False, na=False) | productos_df["producto_id"].astype(str).str.contains(search, case=False, na=False)
                productos_df = productos_df[mask].copy()

            left, right = st.columns([1.1, 1.4], gap="large")

            with left:
                st.subheader(f"Items ({len(productos_df)})")
                for _, p in productos_df.sort_values("nombre").iterrows():
                    vcount = get_variant_count(p["producto_id"])
                    rowcols = st.columns([4,1])
                    with rowcols[0]:
                        img_or_icon = p.get("icono", "🍽️") if not str(p.get("image_url","")) else "🖼️"
                        active_txt = "Activo" if normalize_bool(p.get("activo", True)) else "Inactivo"
                        st.markdown(f"**{img_or_icon} {p['nombre']}**  ")
                        st.caption(
                            f"{p['categoria']} | Precio: {money(p['precio'])} | "
                            f"Costo: {money(p['costo_produccion'])} | "
                            f"Variantes: {vcount} | {active_txt}"
                        )
                    with rowcols[1]:
                        if st.button("Abrir", key=f"open_cfg_{p['producto_id']}", width="stretch"):
                            st.session_state.config_selected_product_id = p["producto_id"]
                            st.rerun()
                    st.divider()

            with right:
                selected_id = st.session_state.get("config_selected_product_id")
                if not selected_id or selected_id not in productos_df["producto_id"].tolist() and selected_id not in pd.DataFrame(load_products(include_inactive=True))["producto_id"].tolist():
                    if len(productos_df):
                        st.session_state.config_selected_product_id = productos_df.iloc[0]["producto_id"]
                        selected_id = st.session_state.config_selected_product_id
                all_products_df = pd.DataFrame(load_products(include_inactive=True))
                selected = all_products_df[all_products_df["producto_id"] == selected_id].iloc[0] if selected_id is not None and not all_products_df[all_products_df["producto_id"] == selected_id].empty else None

                if selected is None:
                    st.info("Selecciona un producto para editarlo.")
                else:
                    st.subheader(str(selected["nombre"]))
                    t1, t2, t3 = st.tabs(["Product", "Variants", "Stock"])

                    with t1:
                        with st.form(f"form_product_{selected_id}"):
                            st.text_input("Product ID", value=str(selected["producto_id"]), disabled=True)
                            nombre = st.text_input("Product name", value=str(selected["nombre"]))
                            categoria = st.text_input("Category", value=str(selected["categoria"]))
                            precio = st.number_input("Precio", min_value=0.0, value=float(selected["precio"]), step=1.0)
                            costo_produccion = st.number_input(
                                "Costo de producción",
                                min_value=0.0,
                                value=float(selected["costo_produccion"]),
                                step=1.0,
                                help="Se propone inicialmente como 50% del precio. Puedes ajustarlo.",
                            )
                            tipo = st.selectbox("Tipo", ["simple", "agua", "refresco", "bolis", "combo", "flauta_individual", "pedido_flautas"], index=["simple", "agua", "refresco", "bolis", "combo", "flauta_individual", "pedido_flautas"].index(str(selected["tipo"])) if str(selected["tipo"]) in ["simple", "agua", "refresco", "bolis", "combo", "flauta_individual", "pedido_flautas"] else 0)
                            icono = st.text_input("Icono", value=str(selected.get("icono", "🍽️")))
                            image_url = st.text_input("Imagen URL", value=str(selected.get("image_url", "")))
                            activo = st.checkbox("Show product on catalog", value=normalize_bool(selected.get("activo", True)))
                            submitted = st.form_submit_button("Save", width="stretch", type="primary")
                            if submitted:
                                producto = {
                                    "producto_id": selected_id,
                                    "nombre": nombre.strip(),
                                    "categoria": categoria.strip().upper() if categoria.strip() else "GENERAL",
                                    "precio": float(precio),
                                    "costo_produccion": float(costo_produccion),
                                    "tipo": tipo,
                                    "icono": icono.strip() if icono.strip() else "🍽️",
                                    "image_url": image_url.strip(),
                                    "requiere_modificador": tipo in ["agua", "refresco", "bolis", "combo", "flauta_individual", "pedido_flautas"],
                                    "precio_variable": tipo in ["refresco", "pedido_flautas"],
                                    "activo": activo,
                                }
                                upsert_product(producto)
                                st.success("Producto guardado.")
                                st.rerun()

                        c1, c2 = st.columns(2)
                        with c1:
                            if st.button("Desactivar / activar", key=f"toggle_{selected_id}", width="stretch"):
                                producto = {k: selected[k] for k in selected.index}
                                producto["activo"] = not normalize_bool(selected.get("activo", True))
                                upsert_product(producto)
                                st.success("Estado actualizado.")
                                st.rerun()
                        with c2:
                            if st.button("Eliminar producto", key=f"delete_{selected_id}", width="stretch"):
                                delete_product(selected_id)
                                st.session_state.config_selected_product_id = None
                                st.success("Producto eliminado.")
                                st.rerun()

                    with t2:
                        st.write("Aqui puedes personalizar las variantes/modificadores del producto.")
                        var_df = load_product_variants(selected_id)
                        if var_df.empty:
                            var_df = pd.DataFrame(columns=["product_id", "group_name", "group_type", "required", "options"])
                        edit_df = var_df[["group_name", "group_type", "required", "options"]].copy() if len(var_df) else pd.DataFrame(columns=["group_name", "group_type", "required", "options"])
                        edited_variants = st.data_editor(
                            edit_df,
                            width="stretch",
                            hide_index=True,
                            num_rows="dynamic",
                            column_config={
                                "group_name": st.column_config.TextColumn("Variant / Modifier name"),
                                "group_type": st.column_config.SelectboxColumn("Type", options=["single", "multi"]),
                                "required": st.column_config.CheckboxColumn("Required"),
                                "options": st.column_config.TextColumn("Options (separadas por comas)"),
                            },
                            key=f"var_editor_{selected_id}"
                        )
                        c1, c2 = st.columns(2)
                        with c1:
                            if st.button("Guardar variantes", key=f"save_vars_{selected_id}", width="stretch", type="primary"):
                                edited_variants["product_id"] = selected_id
                                save_product_variants(selected_id, edited_variants[["product_id", "group_name", "group_type", "required", "options"]])
                                st.success("Variantes guardadas.")
                                st.rerun()
                        with c2:
                            if st.button("Restaurar variantes base", key=f"reset_vars_{selected_id}", width="stretch"):
                                defaults = create_default_variant_rows(selected_id, str(selected["tipo"]))
                                save_product_variants(selected_id, pd.DataFrame(defaults))
                                st.success("Variantes restauradas.")
                                st.rerun()
                        st.caption("Nota: para productos especiales como combo, flauta, agua, refresco y bolis, la app toma estas variantes para el popup de venta.")

                    with t3:
                        st.info("Stock no esta implementado todavia, pero deje esta pestaña para que el flujo se parezca mas a Kyte.")

    with tab_equipo:
        st.subheader("Miembros del equipo")
        if TEAM_CONFIG_FILE.exists():
            equipo_df = pd.read_csv(TEAM_CONFIG_FILE)
        else:
            equipo_df = pd.DataFrame({"empleado": DEFAULT_EMPLEADOS, "activo": [True] * len(DEFAULT_EMPLEADOS)})
        if "activo" not in equipo_df.columns:
            equipo_df["activo"] = True

        edited_team = st.data_editor(
            equipo_df,
            width="stretch",
            hide_index=True,
            num_rows="dynamic",
            column_config={
                "empleado": st.column_config.TextColumn("Colaborador"),
                "activo": st.column_config.CheckboxColumn("Activo"),
            },
            key="editor_equipo_config"
        )

        c1, c2 = st.columns(2)
        with c1:
            if st.button("Guardar equipo", width="stretch", type="primary"):
                save_team_config(edited_team)
                st.success("Equipo guardado. El selector lateral se actualizara.")
                st.rerun()

        with c2:
            if st.button("Restaurar equipo base", width="stretch"):
                pd.DataFrame({"empleado": DEFAULT_EMPLEADOS, "activo": [True] * len(DEFAULT_EMPLEADOS)}).to_csv(TEAM_CONFIG_FILE, index=False, encoding="utf-8-sig")
                st.success("Equipo base restaurado.")
                st.rerun()


# =========================
# APP PRINCIPAL
# =========================

def render_owner_finances():
    st.markdown('<div class="section-title">Finanzas del dueño</div>', unsafe_allow_html=True)
    owner_config = get_streamlit_secret_section("owner_access")
    configured_password = (
        str(owner_config.get("password", "")).strip()
        if owner_config is not None
        else ""
    )
    owner_password = configured_password or os.environ.get(
        "POS_OWNER_PASSWORD",
        "Flauteria#$",
    )

    if not st.session_state.get("owner_finance_unlocked", False):
        st.caption("Se requiere la contraseña del dueño para consultar saldos y movimientos.")
        with st.form("owner_finance_unlock_form"):
            entered_password = st.text_input("Contraseña", type="password")
            unlock_submitted = st.form_submit_button("Desbloquear finanzas", type="primary")
        if unlock_submitted:
            if hmac.compare_digest(
                entered_password.encode("utf-8"),
                owner_password.encode("utf-8"),
            ):
                st.session_state["owner_finance_unlocked"] = True
                st.rerun()
            st.error("La contraseña no es correcta.")
        return

    lock_col, _ = st.columns([1, 5])
    with lock_col:
        if st.button("Bloquear finanzas", key="owner_finance_lock"):
            st.session_state["owner_finance_unlocked"] = False
            st.rerun()

    try:
        settings = load_owner_finance_settings()
        withdrawals = load_owner_cash_withdrawals()
    except (OSError, ValueError, pd.errors.ParserError) as error:
        st.error(f"No se pudieron leer los datos financieros: {error}")
        return

    st.subheader("Saldos iniciales")
    st.caption(
        "Define el saldo que tenías en cada lugar al inicio de la fecha elegida. "
        "Los movimientos anteriores a esa fecha no se incluyen."
    )
    with st.form("owner_finance_initial_balances"):
        initial_cols = st.columns(3)
        with initial_cols[0]:
            initial_date = st.date_input(
                "Fecha de inicio del control",
                value=settings["fecha_inicio"],
                key="owner_finance_initial_date",
            )
        with initial_cols[1]:
            initial_bank = st.number_input(
                "Dinero inicial en banco",
                min_value=0.0,
                value=float(settings["saldo_inicial_banco"]),
                step=100.0,
                key="owner_finance_initial_bank",
            )
        with initial_cols[2]:
            initial_safe = st.number_input(
                "Dinero inicial en caja fuerte",
                min_value=0.0,
                value=float(settings["saldo_inicial_caja_fuerte"]),
                step=100.0,
                key="owner_finance_initial_safe",
            )
        save_initial = st.form_submit_button("Guardar saldos iniciales", type="primary")
    if save_initial:
        try:
            save_owner_finance_settings(initial_date, initial_bank, initial_safe)
        except (OSError, ValueError) as error:
            st.error(f"No se guardaron los saldos iniciales: {error}")
        else:
            st.success("Saldos iniciales guardados.")
            st.rerun()

    if not OWNER_FINANCE_FILE.exists():
        st.warning("Captura y guarda tus saldos iniciales para comenzar el control financiero.")

    st.divider()
    st.subheader("Retiro de efectivo para caja fuerte")
    st.caption("Registra el dinero que retiraste de la caja registradora al final del día.")
    withdrawal_date = st.date_input(
        "Fecha del retiro",
        value=today_cdmx(),
        key="owner_finance_withdrawal_date",
    )
    existing_withdrawal = withdrawals.loc[
        withdrawals["fecha"] == withdrawal_date, "monto"
    ]
    withdrawal_amount = st.number_input(
        "Monto retirado para resguardo",
        min_value=0.0,
        value=float(existing_withdrawal.iloc[0]) if not existing_withdrawal.empty else 0.0,
        step=100.0,
        key=f"owner_finance_withdrawal_amount_{withdrawal_date.isoformat()}",
    )
    if st.button(
        "Guardar retiro del día",
        type="primary",
        key=f"owner_finance_save_withdrawal_{withdrawal_date.isoformat()}",
        disabled=withdrawal_date > today_cdmx(),
    ):
        try:
            save_owner_cash_withdrawal(withdrawal_date, withdrawal_amount)
        except (OSError, ValueError) as error:
            st.error(f"No se guardó el retiro: {error}")
        else:
            st.success("Retiro guardado.")
            st.rerun()

    st.divider()
    try:
        daily = build_owner_finance_daily(settings, withdrawals)
    except (OSError, ValueError, KeyError, pd.errors.ParserError) as error:
        st.error(f"No se pudo calcular el resumen financiero: {error}")
        return
    if daily.empty:
        st.info("No hay fechas para mostrar desde el inicio del control.")
        return

    latest = daily.iloc[-1]
    metrics = st.columns(2)
    metrics[0].metric("Saldo estimado en banco", money(latest["Banco al final"]))
    metrics[1].metric("Saldo estimado en caja fuerte", money(latest["Caja fuerte al final"]))
    st.caption(
        "El banco suma únicamente las ventas con transferencia y el 95.5% de la terminal "
        "del último corte registrado por fecha. Es un saldo estimado; no incluye retiros "
        "ni otros cargos bancarios que no se registren aquí."
    )

    st.subheader("Gastos de surtido y evolución de saldos")
    chart_period = st.selectbox(
        "Periodo del gráfico",
        ["Día", "Última semana", "Últimas 4 semanas", "Periodo específico"],
        key="owner_finance_chart_period",
    )
    today = today_cdmx()
    if chart_period == "Día":
        selected_day = st.date_input(
            "Día a consultar",
            value=today,
            min_value=settings["fecha_inicio"],
            max_value=today,
            key="owner_finance_chart_day",
        )
        period_start = selected_day
        period_end = selected_day
    elif chart_period == "Última semana":
        period_start = max(settings["fecha_inicio"], today - timedelta(days=6))
        period_end = today
    elif chart_period == "Últimas 4 semanas":
        period_start = max(settings["fecha_inicio"], today - timedelta(days=27))
        period_end = today
    else:
        range_cols = st.columns(2)
        with range_cols[0]:
            period_start = st.date_input(
                "Desde",
                value=settings["fecha_inicio"],
                min_value=settings["fecha_inicio"],
                max_value=today,
                key="owner_finance_chart_start",
            )
        with range_cols[1]:
            period_end = st.date_input(
                "Hasta",
                value=today,
                min_value=settings["fecha_inicio"],
                max_value=today,
                key="owner_finance_chart_end",
            )

    chart_daily = daily[
        daily["Fecha"].ge(period_start) & daily["Fecha"].le(period_end)
    ]
    if period_start > period_end:
        st.warning("La fecha inicial del periodo debe ser anterior o igual a la fecha final.")
    elif chart_daily.empty:
        st.info("No hay datos financieros para el periodo seleccionado.")
    else:
        st.caption(
            f"Del {period_start.strftime('%d/%m/%Y')} al {period_end.strftime('%d/%m/%Y')}. "
            "Las barras son compras Surtido; las líneas muestran caja fuerte, banco y su suma."
        )
        st.altair_chart(
            build_owner_finance_chart(chart_daily),
            width="stretch",
        )

    st.subheader("Resumen diario de caja fuerte y banco")
    st.dataframe(
        daily.sort_values("Fecha", ascending=False),
        width="stretch",
        hide_index=True,
        column_config={
            column: st.column_config.NumberColumn(column, format="$%.2f")
            for column in [
                "Caja fuerte al inicio",
                "Compras surtido",
                "Retiro de caja al final del día",
                "Caja fuerte al final",
                "Banco al inicio",
                "Depósito neto del último corte",
                "Banco al final",
            ]
        },
    )
    st.caption(
        "Las compras registradas como Surtido reducen la caja fuerte en su fecha de compra. "
        "El saldo inicial y los movimientos se guardan en archivos locales de la aplicación."
    )

require_streamlit_cloud_access()

if LOGO_FILE.exists():
    st.sidebar.image(str(LOGO_FILE), use_container_width=True)
else:
    st.sidebar.caption("Coloca tu logo en: assets/logo_flauteria.png")

st.sidebar.title("La Flauteria")
empleados_disponibles = load_team_members()
if empleados_disponibles:
    empleado = st.sidebar.selectbox("Colaborador en turno", empleados_disponibles)
else:
    st.sidebar.warning("Activa al menos un colaborador en Configuracion > Equipo.")
    empleado = DEFAULT_EMPLEADOS[0]

page = st.sidebar.radio(
    "Seccion",
    [
        "Fidelización",
        "Checador de entradas",
        "Consumo interno",
        "Compras",
        "Producción",
        "Inventario",
        "Mermas",
        "Corte de caja",
        "Analytics",
        "Costeo",
        "Finanzas (Dueño)",
        "Ventas / POS",
        "Producción sugerida",
        "Gestion de pedidos",
        "Requisicion de compras",
        "Configuracion",
    ],
)

if page != "Finanzas (Dueño)":
    st.session_state["owner_finance_unlocked"] = False

if page == "Fidelización":
    render_fidelity(empleado)
elif page == "Consumo interno":
    render_internal_consumption(empleado)
elif page == "Ventas / POS":
    render_pos(empleado)
elif page == "Compras":
    render_compras(empleado)
elif page == "Costeo":
    render_costeo()
elif page == "Analytics":
    render_analytics()
elif page == "Producción":
    render_produccion(empleado)
elif page == "Inventario":
    render_inventario(empleado)
elif page == "Producción sugerida":
    render_produccion_sugerida()
elif page == "Checador de entradas":
    render_checador()
elif page == "Corte de caja":
    render_corte_caja(empleado)
elif page == "Finanzas (Dueño)":
    render_owner_finances()
elif page == "Gestion de pedidos":
    render_gestion_pedidos(empleado)
elif page == "Mermas":
    render_operacion(empleado)
elif page == "Requisicion de compras":
    render_requisicion(empleado)
else:
    render_configuracion()
