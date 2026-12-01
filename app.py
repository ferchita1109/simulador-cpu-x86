# Simulador de CPU x86 - Arquitectura de Computadores
# Autora: Daniela Martínez Gutiérrez
# Se ejecuta con:  streamlit run app.py

import streamlit as st

st.set_page_config(page_title="Simulador CPU x86", page_icon="🖥️", layout="wide")

# =====================================================================
# 1. LÓGICA DE LA CPU (la misma del cuaderno de Colab)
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
        resultado = ejecutar(registros, banderas, operacion, destino, fuente)
        pasos.append({
            "ip": ip, "ir": ir, "op": operacion, "destino": destino, "fuente": fuente,
            "resultado": resultado, "ancho": 2 if tamano(destino) == 8 else 4,
            "registros": dict(registros), "banderas": dict(banderas),
        })
        ip += 1
    return pasos


def tabla_registros(registros):
    filas = []
    for nombre in REG_16:
        v = registros[nombre]
        binario = format(v, "016b")
        filas.append({
            "Registro": nombre,
            "Hex": f"{v:04X}H",
            "Alto (H)": f"{v >> 8:02X}",
            "Bajo (L)": f"{v & 0xFF:02X}",
            "Binario": " ".join(binario[i:i+4] for i in range(0, 16, 4)),
        })
    return filas


# =====================================================================
# 2. CALCULADORAS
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


# =====================================================================
# 3. INTERFAZ
# =====================================================================

st.title("🖥️ Simulador de CPU x86")
st.caption("Arquitectura de Computadores · registros al estilo DEBUG, ciclo de instrucción y calculadoras · "
           "por Daniela Martínez Gutiérrez")

tab_cpu, tab_calc, tab_ej = st.tabs(["CPU y registros", "Calculadoras", "Ejercicios tipo examen"])

# ---------------------- CPU ----------------------
with tab_cpu:
    if "programa" not in st.session_state:
        st.session_state.programa = (
            "MOV AH,BL     ; ejemplo del examen\n"
            "MOV AL,'A'    ; AL = 41H\n"
            "MOV CX,AX\n"
            "ADD CX,00BF   ; AA41H + BFH\n"
            "SUB BX,BX     ; BX = 0, ZF = 1\n"
            "DEC BX        ; BX = FFFFH, SF = 1"
        )
        for r, v in {"AX": "13F0", "BX": "41AA", "CX": "0000", "DX": "0000"}.items():
            st.session_state[f"ini_{r}"] = v
        st.session_state.paso = 0

    st.subheader("1. Valores iniciales (hexadecimal)")
    cols = st.columns(4)
    iniciales = {}
    for col, r in zip(cols, REG_16):
        texto = col.text_input(r, max_chars=4, key=f"ini_{r}")
        try:
            iniciales[r] = int(texto or "0", 16) & 0xFFFF
        except ValueError:
            col.error("Solo hexadecimal")
            iniciales[r] = 0

    st.subheader("2. Programa")
    programa = st.text_area(
        "Una instrucción por línea. Los números van en hexadecimal, como en DEBUG.",
        key="programa", height=170)
    st.caption("Instrucciones: " + ", ".join(OPERACIONES))

    try:
        pasos = simular(programa, iniciales)
        error = None
    except Exception as e:
        pasos, error = [], str(e)

    if error:
        st.error(f"Error en el programa: {error}")
    else:
        st.subheader("3. Ejecución paso a paso")
        b1, b2, b3, _ = st.columns([1, 1, 1, 2])
        if b1.button("▶ Siguiente instrucción", type="primary"):
            st.session_state.paso = min(st.session_state.paso + 1, len(pasos))
        if b2.button("⏩ Ejecutar todo"):
            st.session_state.paso = len(pasos)
        if b3.button("↺ Reiniciar"):
            st.session_state.paso = 0
        k = min(st.session_state.paso, len(pasos))

        izq, der = st.columns([3, 2])
        with izq:
            if k == 0:
                st.info("Pulsa **Siguiente instrucción** para ver el ciclo FETCH → DECODE → EXECUTE.")
            for i, p in enumerate(pasos[:k][::-1]):
                with st.container(border=True):
                    st.markdown(f"**Instrucción {k - i}: `{p['ir']}`**")
                    st.markdown(f"🔹 **FETCH:** la unidad de control lee la instrucción en IP = `{p['ip']:04X}H` y la carga en el IR.")
                    fuente = f", fuente `{p['fuente']}`" if p["fuente"] else ""
                    st.markdown(f"🔹 **DECODE:** `{p['op']}` ({OPERACIONES[p['op']]}), destino `{p['destino']}`{fuente}.")
                    st.markdown(f"🔹 **EXECUTE:** resultado `{p['resultado']:0{p['ancho']}X}H`. IP avanza a `{p['ip'] + 1:04X}H`.")
        with der:
            actuales = pasos[k - 1]["registros"] if k else iniciales
            banderas = pasos[k - 1]["banderas"] if k else {"ZF": 0, "SF": 0, "CF": 0}
            st.markdown("**Registros**")
            st.dataframe(tabla_registros(actuales), hide_index=True, width="stretch")
            st.markdown("**Banderas**")
            fc = st.columns(3)
            nombres = {"ZF": "Cero", "SF": "Signo", "CF": "Acarreo"}
            for c, (f, v) in zip(fc, banderas.items()):
                c.metric(f"{f} ({nombres[f]})", v)

# ---------------------- CALCULADORAS ----------------------
with tab_calc:
    c1, c2 = st.columns(2)

    with c1.container(border=True):
        st.subheader("Complemento a 2")
        b = st.text_input("Número binario", "101110011000")
        if b and set(b) <= {"0", "1"}:
            uno, dos = complemento_a_2(b)
            st.markdown(f"Se invierten los bits (complemento a 1): `{uno}`  \nSe suma 1: **`{dos}`**")
        else:
            st.warning("Escribe solo ceros y unos.")

    with c2.container(border=True):
        st.subheader("Suma y resta hexadecimal")
        x1, x2, x3 = st.columns([2, 1, 2])
        a = x1.text_input("Primer número", "F0103A8D")
        op = x2.selectbox("Operación", ["−", "+"])
        bb = x3.text_input("Segundo número", "1111FFCE")
        try:
            st.markdown(f"Resultado: **`{operar_hex(a.rstrip('Hh'), bb.rstrip('Hh'), op)}H`**")
        except ValueError:
            st.warning("Escribe números hexadecimales.")

    with c1.container(border=True):
        st.subheader("Bus de direcciones")
        n = st.number_input("Bits del bus", 1, 50, 36)
        unidades = ["bytes", "KB", "MB", "GB", "TB", "PB"]
        k_, resto = divmod(int(n), 10)
        st.markdown(f"2^{n} = {2**int(n):,} bytes = 2^{resto} × 2^{k_*10} = **{2**resto} {unidades[k_]}**".replace(",", "."))

    with c2.container(border=True):
        st.subheader("Tamaño de un bloque de memoria")
        y1, y2 = st.columns(2)
        base = y1.text_input("Dirección base", "103A2")
        final = y2.text_input("Dirección final", "123A1")
        try:
            d = int(final.rstrip("Hh"), 16) - int(base.rstrip("Hh"), 16)
            st.markdown(f"Final − base = **`{d:X}H`** ({d} bytes). Contando la dirección base: "
                        f"{d + 1} bytes = **{(d + 1) / 1024:g} KB**")
        except ValueError:
            st.warning("Escribe direcciones en hexadecimal.")

    with c1.container(border=True):
        st.subheader("Período del reloj")
        mhz = st.number_input("Frecuencia (MHz)", min_value=0.001, value=500.0)
        t = 1 / (mhz * 1e6)
        st.markdown(f"T = 1 / F = 1 / {mhz:g} MHz = **{t*1e9:g} ns** = {t*1e6:g} µs")

    with c2.container(border=True):
        st.subheader("Tamaño del clúster")
        z1, z2 = st.columns(2)
        sec = z1.number_input("Sectores", 1, 100000, 128)
        bps = z2.number_input("Bytes por sector", 1, 8192, 512)
        st.markdown(f"{sec} × {bps} = {sec*bps} bytes = **{sec*bps/1024:g} KB**")

    with c1.container(border=True):
        st.subheader("Carácter a ASCII")
        ch = st.text_input("Carácter", "A", max_chars=1)
        if ch:
            v = ord(ch)
            st.markdown(f"Decimal **{v}** · hexadecimal **{v:02X}H** · binario **{v:08b}**")

# ---------------------- EJERCICIOS ----------------------
EJERCICIOS = [
    ("Registros · DEBUG", "Si AX = 13F0H y BX = 41AAH, ¿cómo quedan después de MOV AH,BL?",
     "AX = AAF0H y BX = 41AAH: solo se copia el byte bajo de BX en el byte alto de AX.",
     {"AX": "13F0", "BX": "41AA", "CX": "0000", "DX": "0000"}, "MOV AH,BL"),
    ("Registros · ASCII", "Si AX = A00AH, ¿qué queda en AL después de MOV AL,'A'?",
     "AL = 41H, porque 'A' es 65 en decimal. AX queda en A041H.",
     {"AX": "A00A", "BX": "0000", "CX": "0000", "DX": "0000"}, "MOV AL,'A'"),
    ("Binario", "¿Cuál es el complemento a 2 de 101110011000?",
     "010001101000: se invierten los bits y se suma 1.", None, None),
    ("Hexadecimal", "¿Cuál es la diferencia entre F0103A8DH y 1111FFCEH?", "DEFE3ABFH.", None, None),
    ("Bus de direcciones", "Con un bus de 36 bits, ¿cuánta memoria se puede direccionar?",
     "64 GB, porque 2^36 = 2^6 × 2^30.", None, None),
    ("Memoria", "Si la dirección base es 103A2H y la final 123A1H, ¿de qué tamaño es el bloque?",
     "1FFFH, que equivale a unos 8 KB.", None, None),
    ("Reloj", "¿Cuál es el período del reloj de un FSB de 500 MHz?", "2 ns, porque T = 1/F.", None, None),
    ("Disco duro", "Si un clúster tiene 128 sectores, ¿qué tamaño tiene?",
     "64 KB, porque 128 × 512 bytes = 65.536 bytes.", None, None),
]

def cargar(ini, prog):
    """Se ejecuta al pulsar el botón, antes de volver a dibujar la página."""
    st.session_state.programa = prog
    for r in REG_16:
        st.session_state[f"ini_{r}"] = ini[r]
    st.session_state.paso = 0


with tab_ej:
    st.caption("Preguntas del estilo del examen final. Las de registros se pueden cargar en el simulador; "
               "las demás se comprueban en la pestaña Calculadoras.")
    cols = st.columns(2)
    for i, (tema, pregunta, respuesta, ini, prog) in enumerate(EJERCICIOS):
        with cols[i % 2].container(border=True):
            st.markdown(f"**{tema}**  \n{pregunta}")
            with st.expander("Ver respuesta"):
                st.write(respuesta)
            if prog:
                st.button("Cargar en el simulador", key=f"ej{i}", on_click=cargar, args=(ini, prog))
                st.caption("Después ve a la pestaña CPU y registros y pulsa Siguiente instrucción.")
