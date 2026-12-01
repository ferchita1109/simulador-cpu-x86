# Simulador de CPU x86 para Arquitectura de Computadores
# Se ejecuta con:  streamlit run app.py

import streamlit as st

st.set_page_config(page_title="Simulador de CPU x86", page_icon="🔷", layout="wide")

# =====================================================================
# ESTILO VISUAL (colores, letras y tarjetas)
# =====================================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stTextInput, .stTextArea { font-family: 'Inter', sans-serif; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 2rem; max-width: 1200px; }

.hero { background: linear-gradient(135deg, #0f2747 0%, #1d4f91 100%); color: #fff;
        border-radius: 18px; padding: 28px 32px; margin-bottom: 18px; }
.hero .curso { color: #a9c4ea; font-size: 13px; font-weight: 600; letter-spacing: .3px; margin-bottom: 6px; }
.hero .docente { color: #d6e4f7; font-size: 14px; margin-top: 14px; }
.hero h1 { color: #fff; font-size: 34px; font-weight: 700; margin: 0 0 8px; padding: 0; }
.hero p { color: #d6e4f7; font-size: 16px; margin: 0; max-width: 760px; line-height: 1.55; }
.chips { margin-top: 16px; display: flex; flex-wrap: wrap; gap: 8px; }
.chip { background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.25);
        border-radius: 999px; padding: 4px 12px; font-size: 13px; color: #fff; }

.regs { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.reg { border: 1px solid #dfe6f0; border-radius: 12px; padding: 12px 14px; background: #fff; }
.reg.cambio { border-color: #1d4f91; background: #eef4ff; }
.reg .nom { font-weight: 700; color: #0f2747; font-size: 14px; }
.reg .hex { font-family: 'JetBrains Mono', monospace; font-size: 26px; font-weight: 700; color: #0f2747; }
.reg.cambio .hex { color: #1d4f91; }
.reg .bytes { font-family: 'JetBrains Mono', monospace; font-size: 13px; color: #5b6b80; }
.reg .bin { font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #8a97a8; margin-top: 2px; }

.flags { display: flex; gap: 8px; margin-top: 10px; }
.flag { flex: 1; text-align: center; border: 1px solid #dfe6f0; border-radius: 10px; padding: 8px; }
.flag b { display: block; font-family: 'JetBrains Mono', monospace; font-size: 20px; color: #0f2747; }
.flag span { font-size: 12px; color: #5b6b80; }
.flag.on { background: #0f2747; border-color: #0f2747; }
.flag.on b, .flag.on span { color: #fff; }

.fases { display: flex; gap: 6px; margin: 6px 0 10px; }
.fase { flex: 1; text-align: center; padding: 8px; border-radius: 10px; font-weight: 600;
        font-size: 13px; background: #f1f4f9; color: #8a97a8; }
.fase.on { background: #1d4f91; color: #fff; }

.paso { border: 1px solid #dfe6f0; border-left: 4px solid #1d4f91; border-radius: 10px;
        padding: 12px 16px; margin-bottom: 10px; background: #fff; }
.paso .ins { font-family: 'JetBrains Mono', monospace; font-weight: 700; color: #0f2747; }
.paso p { margin: 6px 0 0; font-size: 14px; color: #33435a; }
.paso code { font-family: 'JetBrains Mono', monospace; background: #f1f4f9; padding: 1px 5px; border-radius: 4px; }

.res { font-family: 'JetBrains Mono', monospace; font-size: 26px; font-weight: 700; color: #1d4f91; margin: 6px 0; }
.nota { font-size: 14px; color: #5b6b80; }
button[kind="primary"] { background: #1d4f91 !important; border-color: #1d4f91 !important; color: #fff !important; }
button[kind="primary"]:hover { background: #0f2747 !important; }
.stTabs [aria-selected="true"] { color: #1d4f91 !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color: #1d4f91 !important; }
</style>
""", unsafe_allow_html=True)

# =====================================================================
# 1. LÓGICA DE LA CPU
# =====================================================================

REG_16 = ["AX", "BX", "CX", "DX"]

# AH, AL, BH... son las dos mitades de AX, BX...
REG_8 = {
    "AH": ("AX", "alto"), "AL": ("AX", "bajo"),
    "BH": ("BX", "alto"), "BL": ("BX", "bajo"),
    "CH": ("CX", "alto"), "CL": ("CX", "bajo"),
    "DH": ("DX", "alto"), "DL": ("DX", "bajo"),
}

OPERACIONES = {
    "MOV": "copia la fuente en el destino",
    "ADD": "suma la fuente al destino",
    "SUB": "resta la fuente al destino",
    "CMP": "resta sin guardar el resultado, solo cambia banderas",
    "AND": "Y lógica bit a bit",
    "OR":  "O lógica bit a bit",
    "XOR": "O exclusiva bit a bit",
    "INC": "suma 1",
    "DEC": "resta 1",
    "NOT": "invierte todos los bits",
}


def tamano(reg):
    """16 si es AX, BX...; 8 si es AH, AL..."""
    return 16 if reg in REG_16 else 8


def leer(registros, reg):
    if reg in REG_16:
        return registros[reg]
    padre, parte = REG_8[reg]
    if parte == "alto":
        return registros[padre] >> 8          # byte alto
    return registros[padre] & 0xFF            # byte bajo


def escribir(registros, reg, valor):
    if reg in REG_16:
        registros[reg] = valor & 0xFFFF
        return
    padre, parte = REG_8[reg]
    valor = valor & 0xFF
    if parte == "alto":
        registros[padre] = (valor << 8) | (registros[padre] & 0x00FF)
    else:
        registros[padre] = (registros[padre] & 0xFF00) | valor


def valor_fuente(registros, texto):
    """Convierte la fuente (registro, número hex o carácter) en un número."""
    texto = texto.strip()
    if texto.upper() in REG_16 or texto.upper() in REG_8:
        return leer(registros, texto.upper())
    if len(texto) == 3 and texto[0] == "'" and texto[2] == "'":
        return ord(texto[1])                   # código ASCII
    return int(texto.upper().rstrip("H"), 16)  # hexadecimal


def decodificar(instruccion):
    """'MOV AH,BL' -> ('MOV', 'AH', 'BL')"""
    instruccion = instruccion.split(";")[0].strip()
    partes = instruccion.split(maxsplit=1)
    operacion = partes[0].upper()
    if operacion not in OPERACIONES:
        raise ValueError(f"La instrucción {operacion} no está soportada")
    operandos = partes[1].split(",") if len(partes) > 1 else []
    if not operandos:
        raise ValueError(f"A {operacion} le falta el destino")
    destino = operandos[0].strip().upper()
    if destino not in REG_16 and destino not in REG_8:
        raise ValueError(f"{destino} no es un registro válido")
    fuente = operandos[1].strip() if len(operandos) > 1 else None
    if operacion not in ("INC", "DEC", "NOT") and fuente is None:
        raise ValueError(f"A {operacion} le falta la fuente")
    if fuente and (fuente.upper() in REG_16 or fuente.upper() in REG_8):
        if tamano(fuente.upper()) != tamano(destino):
            raise ValueError(f"{destino} y {fuente.upper()} son de tamaños distintos")
    return operacion, destino, fuente


def ejecutar(registros, banderas, operacion, destino, fuente):
    bits = tamano(destino)
    maximo = 0xFF if bits == 8 else 0xFFFF
    bit_signo = 0x80 if bits == 8 else 0x8000
    a = leer(registros, destino)
    b = valor_fuente(registros, fuente) if fuente else 0
    if b > maximo:
        raise ValueError(f"El valor no cabe en {destino} ({bits} bits)")
    acarreo = banderas["CF"]
    cambia_banderas = True

    if operacion == "MOV":
        resultado = b
        cambia_banderas = False
    elif operacion == "ADD":
        resultado = a + b
        acarreo = 1 if resultado > maximo else 0
    elif operacion in ("SUB", "CMP"):
        resultado = a - b
        acarreo = 1 if a < b else 0
    elif operacion == "AND":
        resultado, acarreo = a & b, 0
    elif operacion == "OR":
        resultado, acarreo = a | b, 0
    elif operacion == "XOR":
        resultado, acarreo = a ^ b, 0
    elif operacion == "INC":
        resultado = a + 1
    elif operacion == "DEC":
        resultado = a - 1
    elif operacion == "NOT":
        resultado = ~a
        cambia_banderas = False

    resultado = resultado & maximo
    if operacion != "CMP":
        escribir(registros, destino, resultado)
    if cambia_banderas:
        banderas["ZF"] = 1 if resultado == 0 else 0
        banderas["SF"] = 1 if resultado & bit_signo else 0
        banderas["CF"] = acarreo
    return resultado


def simular(programa, iniciales):
    """Ejecuta todo el programa y guarda cada paso para mostrarlo."""
    registros = dict(iniciales)
    banderas = {"ZF": 0, "SF": 0, "CF": 0}
    pasos = []
    ip = 0x0100
    lineas = [l for l in programa.split("\n") if l.split(";")[0].strip()]
    for linea in lineas:
        ir = " ".join(linea.split(";")[0].split())
        operacion, destino, fuente = decodificar(ir)
        antes = dict(registros)
        resultado = ejecutar(registros, banderas, operacion, destino, fuente)
        pasos.append({
            "ip": ip, "ir": ir, "op": operacion, "destino": destino, "fuente": fuente,
            "resultado": resultado, "ancho": 2 if tamano(destino) == 8 else 4,
            "registros": dict(registros), "banderas": dict(banderas),
            "cambios": [r for r in REG_16 if registros[r] != antes[r]],
        })
        ip += 1
    return pasos


# =====================================================================
# 2. FUNCIONES DE DIBUJO (tarjetas de registros, banderas y fases)
# =====================================================================

def html_registros(registros, cambios):
    tarjetas = ""
    for r in REG_16:
        v = registros[r]
        b = format(v, "016b")
        b = " ".join(b[i:i+4] for i in range(0, 16, 4))
        clase = "reg cambio" if r in cambios else "reg"
        tarjetas += (f'<div class="{clase}"><div class="nom">{r}</div>'
                     f'<div class="hex">{v:04X}H</div>'
                     f'<div class="bytes">{r[0]}H = {v >> 8:02X} · {r[0]}L = {v & 0xFF:02X}</div>'
                     f'<div class="bin">{b}</div></div>')
    return f'<div class="regs">{tarjetas}</div>'


def html_banderas(banderas):
    nombres = {"ZF": "Cero", "SF": "Signo", "CF": "Acarreo"}
    cajas = "".join(f'<div class="flag{" on" if v else ""}"><b>{f}={v}</b><span>{nombres[f]}</span></div>'
                    for f, v in banderas.items())
    return f'<div class="flags">{cajas}</div>'


def html_fases(activa):
    nombres = ["FETCH", "DECODE", "EXECUTE"]
    return '<div class="fases">' + "".join(
        f'<div class="fase{" on" if i == activa else ""}">{n}</div>' for i, n in enumerate(nombres)) + "</div>"


def texto_fase(p, fase):
    if fase == 0:
        return f"La unidad de control lee la instrucción en IP = <code>{p['ip']:04X}H</code> y la carga en el registro de instrucción (IR)."
    if fase == 1:
        fuente = f", fuente <code>{p['fuente']}</code>" if p["fuente"] else ""
        return f"Código de operación <code>{p['op']}</code> ({OPERACIONES[p['op']]}), destino <code>{p['destino']}</code>{fuente}."
    return (f"Resultado <code>{p['resultado']:0{p['ancho']}X}H</code> guardado en <code>{p['destino']}</code>. "
            f"IP avanza a <code>{p['ip'] + 1:04X}H</code>.")


# =====================================================================
# 3. ENCABEZADO
# =====================================================================

st.markdown("""
<div class="hero">
  <div class="curso">Arquitectura de Computadores · Universidad Distrital Francisco José de Caldas · Facultad Tecnológica</div>
  <h1>Simulador de CPU x86</h1>
  <p>Herramienta didáctica para Arquitectura de Computadores. Permite escribir instrucciones en
  ensamblador al estilo DEBUG y ver, fase por fase, cómo la CPU las busca, decodifica y ejecuta,
  cómo cambian los registros y las banderas, y resolver los cálculos más comunes del curso.</p>
  <div class="chips">
    <span class="chip">Registros AX · BX · CX · DX</span>
    <span class="chip">Ciclo fetch · decode · execute</span>
    <span class="chip">Banderas ZF · SF · CF</span>
    <span class="chip">Complemento a 2 y hexadecimal</span>
    <span class="chip">Memoria, bus y reloj</span>
  </div>
  <div class="docente">Docente: Norberto Novoa</div>
</div>
""", unsafe_allow_html=True)

tab_cpu, tab_calc, tab_ej, tab_guia = st.tabs(["Simulador", "Calculadoras", "Ejercicios", "Guía de uso"])

# =====================================================================
# 4. PESTAÑA SIMULADOR
# =====================================================================
with tab_cpu:
    if "programa" not in st.session_state:
        st.session_state.programa = (
            "MOV AH,BL     ; copia BL en AH\n"
            "MOV AL,'A'    ; AL = 41H\n"
            "MOV CX,AX\n"
            "ADD CX,00BF   ; AA41H + BFH\n"
            "SUB BX,BX     ; BX = 0, ZF = 1\n"
            "DEC BX        ; BX = FFFFH, SF = 1"
        )
        for r, v in {"AX": "13F0", "BX": "41AA", "CX": "0000", "DX": "0000"}.items():
            st.session_state[f"ini_{r}"] = v
        st.session_state.fase = 0

    izq, der = st.columns([1.15, 1], gap="large")

    with izq:
        st.markdown("#### Programa")
        programa = st.text_area("Una instrucción por línea. Los números van en hexadecimal, como en DEBUG.",
                                key="programa", height=180)
        st.caption("Instrucciones disponibles: " + " · ".join(OPERACIONES))
        st.markdown("#### Valores iniciales")
        cols = st.columns(4)
        iniciales = {}
        for col, r in zip(cols, REG_16):
            texto = col.text_input(r, max_chars=4, key=f"ini_{r}")
            try:
                iniciales[r] = int(texto or "0", 16) & 0xFFFF
            except ValueError:
                col.error("Hex")
                iniciales[r] = 0

    try:
        pasos = simular(programa, iniciales)
        error = None
    except Exception as e:
        pasos, error = [], str(e)

    total = len(pasos) * 3
    fase_global = min(st.session_state.fase, total)

    with der:
        st.markdown("#### Ejecución")
        if error:
            st.error(f"Error en el programa: {error}")
        else:
            b1, b2, b3 = st.columns(3)
            if b1.button("Siguiente fase", type="primary", width="stretch"):
                st.session_state.fase = min(st.session_state.fase + 1, total)
            if b2.button("Ejecutar todo", width="stretch"):
                st.session_state.fase = total
            if b3.button("Reiniciar", width="stretch"):
                st.session_state.fase = 0
            fase_global = min(st.session_state.fase, total)

            completas = fase_global // 3          # instrucciones ya ejecutadas
            parcial = fase_global % 3             # fase de la instrucción en curso
            if fase_global == 0:
                actual, fase_act = None, None
            elif parcial == 0:
                actual, fase_act = pasos[completas - 1], 2
            else:
                actual, fase_act = pasos[completas], parcial - 1

            st.markdown(html_fases(fase_act), unsafe_allow_html=True)
            if actual:
                st.markdown(f'<div class="paso"><span class="ins">{actual["ir"]}</span>'
                            f'<p>{texto_fase(actual, fase_act)}</p></div>', unsafe_allow_html=True)
            else:
                st.info("Pulsa **Siguiente fase** para recorrer el ciclo de la primera instrucción.")

            regs = pasos[completas - 1]["registros"] if completas else iniciales
            flags = pasos[completas - 1]["banderas"] if completas else {"ZF": 0, "SF": 0, "CF": 0}
            cambios = pasos[completas - 1]["cambios"] if completas and parcial == 0 else []
            st.markdown(html_registros(regs, cambios), unsafe_allow_html=True)
            st.markdown(html_banderas(flags), unsafe_allow_html=True)
            st.caption(f"Instrucción {min(completas + (1 if parcial else 0), len(pasos))} de {len(pasos)} · "
                       f"IP = {0x100 + completas:04X}H")

    if not error and completas:
        with st.expander(f"Historial de ejecución ({completas} instrucciones)"):
            for p in pasos[:completas]:
                st.markdown(f"`{p['ip']:04X}H`  **{p['ir']}** → {p['destino']} = "
                            f"`{p['resultado']:0{p['ancho']}X}H`")

# =====================================================================
# 5. PESTAÑA CALCULADORAS
# =====================================================================

def complemento_a_2(binario):
    n = len(binario)
    c1 = "".join("1" if b == "0" else "0" for b in binario)
    c2 = format((int(c1, 2) + 1) % (2 ** n), f"0{n}b")
    return c1, c2


def operar_hex(a, b, operacion):
    ancho = max(len(a), len(b))
    x, y = int(a, 16), int(b, 16)
    r = (x - y if operacion == "−" else x + y) % (16 ** ancho)
    return f"{r:0{ancho}X}"


def resultado(valor, nota):
    st.markdown(f'<div class="res">{valor}</div><div class="nota">{nota}</div>', unsafe_allow_html=True)


with tab_calc:
    c1, c2 = st.columns(2, gap="large")

    with c1.container(border=True):
        st.markdown("#### Complemento a 2")
        b = st.text_input("Número binario", "101110011000")
        if b and set(b) <= {"0", "1"}:
            uno, dos = complemento_a_2(b)
            resultado(dos, f"Se invierten los bits ({uno}) y se suma 1.")
        else:
            st.warning("Escribe solo ceros y unos.")

    with c2.container(border=True):
        st.markdown("#### Suma y resta hexadecimal")
        x1, x2, x3 = st.columns([2, 1, 2])
        a = x1.text_input("Primer número", "F0103A8D")
        op = x2.selectbox("Operación", ["−", "+"])
        bb = x3.text_input("Segundo número", "1111FFCE")
        try:
            resultado(operar_hex(a.rstrip("Hh"), bb.rstrip("Hh"), op) + "H",
                      "Se opera dígito a dígito en base 16, de derecha a izquierda.")
        except ValueError:
            st.warning("Escribe números hexadecimales.")

    with c1.container(border=True):
        st.markdown("#### Bus de direcciones")
        n = int(st.number_input("Bits del bus", 1, 50, 36))
        unidades = ["bytes", "KB", "MB", "GB", "TB", "PB"]
        k_, resto = divmod(n, 10)
        resultado(f"{2**resto} {unidades[k_]}",
                  f"2^{n} = 2^{resto} × 2^{k_*10} = {2**n:,} bytes direccionables.".replace(",", "."))

    with c2.container(border=True):
        st.markdown("#### Tamaño de un bloque de memoria")
        y1, y2 = st.columns(2)
        base = y1.text_input("Dirección base", "103A2")
        final = y2.text_input("Dirección final", "123A1")
        try:
            d = int(final.rstrip("Hh"), 16) - int(base.rstrip("Hh"), 16)
            resultado(f"{d:X}H ≈ {(d + 1) / 1024:g} KB",
                      f"Final − base = {d:X}H ({d} bytes). Contando la dirección base: {d + 1} bytes.")
        except ValueError:
            st.warning("Escribe direcciones en hexadecimal.")

    with c1.container(border=True):
        st.markdown("#### Período del reloj")
        mhz = st.number_input("Frecuencia (MHz)", min_value=0.001, value=500.0)
        t = 1 / (mhz * 1e6)
        resultado(f"{t*1e9:g} ns", f"T = 1 / F = 1 / {mhz:g} MHz = {t*1e6:g} µs.")

    with c2.container(border=True):
        st.markdown("#### Tamaño del clúster")
        z1, z2 = st.columns(2)
        sec = z1.number_input("Sectores", 1, 100000, 128)
        bps = z2.number_input("Bytes por sector", 1, 8192, 512)
        resultado(f"{sec*bps/1024:g} KB", f"{sec} × {bps} bytes = {sec*bps} bytes.")

    with c1.container(border=True):
        st.markdown("#### Carácter a ASCII")
        ch = st.text_input("Carácter", "A", max_chars=1)
        if ch:
            v = ord(ch)
            resultado(f"{v:02X}H", f"Decimal {v} · binario {v:08b}.")

# =====================================================================
# 6. PESTAÑA EJERCICIOS
# =====================================================================
EJERCICIOS = [
    ("Registros", "Si AX = 13F0H y BX = 41AAH, ¿cómo quedan después de MOV AH,BL?",
     "AX = AAF0H y BX = 41AAH: solo se copia el byte bajo de BX en el byte alto de AX.",
     {"AX": "13F0", "BX": "41AA", "CX": "0000", "DX": "0000"}, "MOV AH,BL"),
    ("Registros y ASCII", "Si AX = A00AH, ¿qué queda en AL después de MOV AL,'A'?",
     "AL = 41H, porque 'A' es 65 en decimal. AX queda en A041H.",
     {"AX": "A00A", "BX": "0000", "CX": "0000", "DX": "0000"}, "MOV AL,'A'"),
    ("Banderas", "Si AX = BX = 0005H, ¿qué bandera se activa con CMP AX,BX?",
     "ZF = 1, porque la resta da cero. CMP no modifica AX.",
     {"AX": "0005", "BX": "0005", "CX": "0000", "DX": "0000"}, "CMP AX,BX"),
    ("Binario", "¿Cuál es el complemento a 2 de 101110011000?",
     "010001101000: se invierten los bits y se suma 1.", None, None),
    ("Hexadecimal", "¿Cuál es la diferencia entre F0103A8DH y 1111FFCEH?", "DEFE3ABFH.", None, None),
    ("Bus de direcciones", "Con un bus de 36 bits, ¿cuánta memoria se puede direccionar?",
     "64 GB, porque 2^36 = 2^6 × 2^30.", None, None),
    ("Memoria", "Si la dirección base es 103A2H y la final 123A1H, ¿de qué tamaño es el bloque?",
     "1FFFH, que equivale a unos 8 KB.", None, None),
    ("Reloj", "¿Cuál es el período del reloj de un FSB de 500 MHz?", "2 ns, porque T = 1/F.", None, None),
]


def cargar(ini, prog):
    """Se ejecuta al pulsar el botón, antes de volver a dibujar la página."""
    st.session_state.programa = prog
    for r in REG_16:
        st.session_state[f"ini_{r}"] = ini[r]
    st.session_state.fase = 0


with tab_ej:
    st.caption("Preguntas de práctica. Las de registros se cargan en el simulador; las demás se "
               "comprueban en Calculadoras.")
    cols = st.columns(2, gap="large")
    for i, (tema, pregunta, respuesta, ini, prog) in enumerate(EJERCICIOS):
        with cols[i % 2].container(border=True):
            st.markdown(f"**{tema}**  \n{pregunta}")
            with st.expander("Ver respuesta"):
                st.write(respuesta)
            if prog:
                st.button("Cargar en el simulador", key=f"ej{i}", on_click=cargar, args=(ini, prog))

# =====================================================================
# 7. PESTAÑA GUÍA
# =====================================================================
with tab_guia:
    g1, g2 = st.columns(2, gap="large")
    with g1:
        st.markdown("""
#### Cómo usar el simulador
1. Escribe el programa, una instrucción por línea (por ejemplo `MOV AH,BL`).
2. Ajusta los valores iniciales de AX, BX, CX y DX en hexadecimal.
3. Pulsa **Siguiente fase** para avanzar por FETCH, DECODE y EXECUTE.
4. Observa los registros que cambian (resaltados en azul) y las banderas.

#### Formato de las instrucciones
- Registros de 16 bits: `AX`, `BX`, `CX`, `DX`
- Registros de 8 bits: `AH`, `AL`, `BH`, `BL`, `CH`, `CL`, `DH`, `DL`
- Números en hexadecimal: `41AA` o `41AAH`
- Caracteres entre comillas simples: `'A'`
- Comentarios después de punto y coma: `; comentario`
""")
    with g2:
        st.markdown("""
#### Conceptos clave
- **Registro:** memoria muy rápida dentro de la CPU. AX se divide en AH (byte alto) y AL (byte bajo).
- **Ciclo de instrucción:** la CPU busca la instrucción (fetch), identifica qué hacer (decode) y la realiza (execute).
- **IP:** puntero de instrucción; indica la dirección de la siguiente instrucción.
- **ZF:** se activa cuando el resultado es cero.
- **SF:** se activa cuando el bit más alto del resultado es 1 (negativo).
- **CF:** se activa con acarreo en una suma o préstamo en una resta.
""")
