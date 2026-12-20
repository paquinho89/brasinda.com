def xerar_pdf_contrato(evento, organizador):
    """
    Xera un PDF co contrato de colaboración, cos datos personalizados do evento e organizador.
    Retorna un BytesIO listo para enviar como adxunto.
    """
    import textwrap
    max_width = 90  # número de caracteres aproximado para ancho A4 (ajustable)
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    from io import BytesIO
    import datetime

    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 60

    # Logo brasinda á esquerda no alto
    import os
    from django.conf import settings
    logo_path = os.path.join(settings.BASE_DIR, "BACKEND", "organizador", "formato_email", "branding", "logo.png")
    def draw_logo():
        from PIL import Image
        if not os.path.exists(logo_path):
            return
        img = Image.open(logo_path).convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        bg.alpha_composite(img)
        img = bg.convert("RGB")
        logo_h = 60
        logo_w = logo_h * img.width / img.height  # manter proporción
        p.drawInlineImage(img, 40, height - 90, width=logo_w, height=logo_h)

    draw_logo()

    # Título centrado
    p.setFont("Helvetica-Bold", 18)
    p.drawCentredString(width/2, y, "Contrato de colaboración")
    y -= 40

    # Datos do organizador e evento
    data = getattr(evento, 'data_evento', None)
    import datetime
    if isinstance(data, datetime.datetime):
        data_str = data.strftime('%A, %d de %B de %Y ás %H:%M')
    else:
        data_str = str(data) if data else ""
    lines = []
    for line in lines:
        wrapped = textwrap.wrap(line, width=max_width)
        for wline in wrapped:
            p.drawString(160, y, wline)
            y -= 16
    y -= 10

    # Texto do contrato (con saltos de liña)
    data_sinatura = datetime.datetime.now().strftime('%d/%m/%Y')
    email_organizador = (organizador.get('email', '') or '').strip() or 'non hai email'
    # Recoller datos extra do evento
    tipo_gestion = (getattr(evento, 'tipo_gestion_entrada', '') or getattr(evento, 'tipo_gestion', '') or '').strip().lower()
    procedemento_cobro_manual = getattr(evento, 'procedimiento_cobro_manual', None)
    tipo_xestion_text = tipo_gestion
    if procedemento_cobro_manual:
        tipo_xestion_text = f"{tipo_xestion_text} ({procedemento_cobro_manual})"
    prezo_evento = getattr(evento, 'prezo_recibe_organizador', '')
    prezo_pvp = getattr(evento, 'prezo_venta', '')
    entradas_venta = getattr(evento, 'entradas_venta', '')
    gastos_xestion = getattr(evento, 'gastos_xestion', '')
    # IVE da entrada: porcentaxe seleccionado no modelo (0, 10 ou 21)
    ive_rate = (getattr(evento, 'ive_seleccionado', 0) or 0) / 100.0
    # Se o organizador asume os gastos de xestión, réstanse do que recibe;
    # se non, súmanse ao prezo de venta da entrada
    organizer_asume_gastos = bool(getattr(evento, 'asume_gastos_organizador', False))
    def safe_number(value):
        try:
            return float(str(value).replace(',', '.'))
        except Exception:
            return None
    is_gratis = tipo_gestion == 'gratis' or (
        safe_number(prezo_evento) == 0 and safe_number(prezo_pvp) == 0
    )
    is_manual_gestion = tipo_gestion == 'manual'

    def format_value(value):
        try:
            n = float(str(value).replace(',', '.'))
            return f"{n:.2f}".replace('.', ',')
        except Exception:
            return str(value or "[por cubrir]")

    def format_euro(value):
        try:
            n = float(str(value).replace(',', '.'))
            return f"{n:.2f}".replace('.', ',') + " €"
        except Exception:
            return str(value or "[por cubrir]")

    prezo_base_text = format_value(getattr(evento, 'prezo_base', ''))
    prezo_base_euro_text = format_euro(getattr(evento, 'prezo_base', ''))
    prezo_recibe_text = format_euro(prezo_evento)
    prezo_pvp_text = format_euro(prezo_pvp)
    iva_amount = None
    try:
        base = float(str(getattr(evento, 'prezo_base', '')).replace(',', '.'))
        iva_amount = base * float(ive_rate)
    except Exception:
        base = None
    iva_text = format_euro(iva_amount) + f" ({int(ive_rate * 100)}%)" if iva_amount is not None else "[por cubrir]"
    prezo_recibe_num = safe_number(prezo_evento)
    prezo_pvp_num = safe_number(prezo_pvp)
    gastos_total_num = (
        abs(prezo_pvp_num - prezo_recibe_num)
        if prezo_pvp_num is not None and prezo_recibe_num is not None
        else None
    )
    gastos_base_num = gastos_total_num / 1.21 if gastos_total_num is not None else None
    gastos_ive_num = gastos_base_num * 0.21 if gastos_base_num is not None else None
    gastos_base_text = format_euro(gastos_base_num)
    gastos_ive_text = format_euro(gastos_ive_num)
    gastos_xestion_total_text = format_euro((gastos_base_num + gastos_ive_num) if gastos_base_num is not None and gastos_ive_num is not None else None)
    importe_recibido_formula = f"→ {prezo_base_text} € + {iva_text}"
    if organizer_asume_gastos:
        importe_recibido_formula += f" - {gastos_xestion_total_text} (Xestión)"
    importe_recibido_formula += f" = {prezo_recibe_text}"
    prezo_venta_formula = f"→ {prezo_base_text} € + {iva_text}"
    if not organizer_asume_gastos:
        prezo_venta_formula += f" + {gastos_xestion_total_text} (Xestión)"
    

    # Buscar zonas e prezos se existen (fix: non usar 'all' como valor por defecto)
    zonas = []
    try:
        zonas_manager = getattr(evento, 'zonas', None)
        if zonas_manager is not None and hasattr(zonas_manager, 'all'):
            zonas = list(zonas_manager.all())
        elif isinstance(zonas_manager, list):
            zonas = zonas_manager
    except Exception:
        zonas = []

    prezos_zonas_lines = []
    if zonas:
        prezos_zonas_lines.append("• Prezos por zona:")
        for z in zonas:
            nome = getattr(z, 'nome', str(z))
            prezo = getattr(z, 'prezo', None)
            prezo_pvp_z = getattr(z, 'prezo_venta', None)
            partes = []
            if prezo is not None:
                partes.append(f"{prezo} €")
            if prezo_pvp_z is not None:
                try:
                    pvp_fmt = f"{float(prezo_pvp_z):.2f} € (PVP)"
                except Exception:
                    pvp_fmt = f"{prezo_pvp_z} € (PVP)"
                partes.append(pvp_fmt)
            prezo_str = ', '.join(partes) if partes else "-"
            prezos_zonas_lines.append(f"    - {nome}: {prezo_str}")

    nota_lugar = getattr(evento, 'nota_lugar', None)
    lugar_text = getattr(evento, 'localizacion', '')
    if nota_lugar:
        lugar_text = f"{lugar_text} ({nota_lugar})"
    contrato_text = [
        "REUNIDOS",
        "Dunha parte, Francisco Álvarez González, con NIF 34628886V, maior de idade e con enderezo fiscal Estrada de Castela Nº 151 Verín (Ourense) e representante de Eventos Brasinda, en adiante “a Plataforma”.",
        f"E doutra parte, {organizador.get('nome_organizador', '')}, maior de idade, con NIF {organizador.get('nif_cif', '')}, domicilio en {organizador.get('enderezo_fiscal', '')} e email {email_organizador}, en adiante 'o Organizador'.",
        "Ambas partes recoñecen a capacidade legal suficiente e",
        "",
        "",
        "EXPOÑEN",
        "que a Plataforma ofrece un servizo tecnolóxico de publicación e venda/reserva de entradas para eventos a través dunha páxina web.",
        "que o Organizador é responsable da planificación, xestión e execución do evento descrito.",
        "que ambas partes desexan regular a súa relación de colaboración exclusivamente para a venda ou reserva de entradas do evento.",
        "",
        "",
        "CLÁUSULAS",
        "1. OBXECTO DO CONTRATO",
        "O presente contrato regula a colaboración para a publicación, venda ou reserva de entradas do seguinte evento.",
            f"• Evento: {getattr(evento, 'nome_evento', '')}",
            f"• Data: {data_str}",
            f"• Lugar: {lugar_text}",
            f"• Tipo xestión entrada: {tipo_xestion_text}",
    ]
    if prezos_zonas_lines:
        contrato_text.extend(prezos_zonas_lines)
    elif is_gratis:
        contrato_text.append("• Evento Gratuíto")
    elif is_manual_gestion:
        contrato_text.append(f"• Prezo venta: {prezo_pvp_text}")
    else:
        # O prezo do evento é o prezo de venta ao público (PVP)
        contrato_text.append(f"• Prezo evento: {prezo_pvp_text}")

    if not is_gratis and not is_manual_gestion:
        # Fórmulas do desglose (texto apagado):
        # - Se o organizador ASUME os gastos: o comprador paga base + IVE,
        #   e os gastos réstanse do importe que recibe o organizador.
        # - Se NON os asume: os gastos súmanse ao prezo de venta,
        #   e o organizador recibe base + IVE.
        if organizer_asume_gastos:
            formula_recibe = f"{prezo_base_text} € + {iva_text} - {gastos_xestion_total_text} (Xestión) = {prezo_recibe_text}"
            formula_venta = f"{prezo_base_text} € + {iva_text} = {prezo_pvp_text}"
        else:
            formula_recibe = f"{prezo_base_text} € + {iva_text} = {prezo_recibe_text}"
            formula_venta = f"{prezo_base_text} € + {iva_text} + {gastos_xestion_total_text} (Xestión) = {prezo_pvp_text}"
        contrato_text.extend([
            f"• Prezo Base: {prezo_base_euro_text}",
            f"• Gastos de xestión: {gastos_xestion_total_text}",
            f"__MUTED__{gastos_base_text} (5%) + {gastos_ive_text} (IVE da xestión 21%)",
            f"• IVE: {iva_text}",
            f"• Importe recibido: {prezo_recibe_text}",
            f"__MUTED__{formula_recibe}",
            f"• Prezo venta: {prezo_pvp_text}",
            f"__MUTED__{formula_venta}",
        ])
    contrato_text.extend([
        f"• Número de entradas á venda: {entradas_venta}",
        "",
        "",
        "2. ROL DA PLATAFORMA",
        "A Plataforma actúa unicamente como intermediario tecnolóxico, proporcionando:",
            "• Publicación do evento na web (brasinda.com)",
            "• Sistema de venda ou reserva de entradas",
            "• Liquidación dos pagos ao organizador, descontando os gastos de xestión acordados",
            "• Xestión dos reembolsos, no caso de que o organizador así o solicite",
        "",
        "",
        "A Plataforma non é organizadora nin a promotora do evento.",
        "",
        "3. RESPONSABILIDADE DO ORGANIZADOR",
        "O Organizador é o único responsable da:",
            "• Legalidade do evento e permisos necesarios",
            "• No caso de tratarse de eventos con contido musical, audiovisual ou artístico, cumprir coas obrigas de propiedade intelectual que apliquen",
            "• Seguridade, licenzas, seguros e cumprimento normativo",
            "• Execución e realización do evento",
            "• Contido, artistas ou actividades do evento",
            "• Atención ao público e reclamacións",
        "",
        "4. PAGOS E LIQUIDACIÓN",
        "No caso de que os pagos se realicen a través da páxina web, os ingresos pola venda de entradas serán:",
            "• Recollidos a través do noso proveedor financiero Stripe, págandose a reserva coas tarxetas Euro 600, Visa, Mastercard ou Bizum",
            "• Transferidos ao Organizador descontando as comisións acordadas",
            "• No prazo de 4 días contados a partir das 23:59 horas do día no que finaliza o evento, o Organizador poderá realizar a liquidación do evento a través do noso proveedor financeiro (Stripe).",
        "",
        "5. CANCELACIÓNS E DEVOLUCIÓNS",
        "• No caso da cancelación ou calquera tipo de cambio (data, local, artistas...), o Organizador será responsable de informar á plataforma.",
        "• No caso de cancelación, aplazamento ou descrición significativamente distinta ao evento real, o importe da entrada será reembolsado ao comprador utilizando o mesmo método de pago utilizado para a compra sempre que a plataforma o considere necesario. Este punto aplica a aqueles eventos cuxo importe da entrada se xestione a través da páxina web.",
        "• No caso de cancelación, aplazamento ou descrición significativamente distinta ao evento real, o proceso de reembolso será xestionado polo Organizador. Este punto aplica aos eventos cuxo importe da entrada se xestione directamente co organizador.",
        "• Para as reservas cuxo importe da venta se xestione a través da páxina web, devolverase o importe íntegro da entrada ao comprador",
        "• Para todas as disputas relacionadas con reembolsos, a Plataforma terá o dereito de realizar reembolsos en nome do Organizador e sen necessidade da súa autorización.",
        "• A Plataforma podrá esixir ao Organizador que sexa o principal punto de contacto dos consumidores.",
        "• En caso de cancelacións cuxo importe da entrada se xestione a través da web, o Organizador asumirá os gastos de xestión.",
        "",
        "6. PROTECCIÓN E INDEMNIZACIÓN",
        "O Organizador comprométese a manter indemne á Plataforma fronte a: ",
            "• Reclamacións de asistentes ou terceiros",
            "• Sancións administrativas derivadas do evento",
            "• Danos ou incidentes durante o evento",
            "• Incumprimentos legais do Organizador",
        "",
        "7. DATOS E VERACIDADE",
        "O Organizador declara que toda a información proporcionada é veraz e que dispón de autorizacións, seguros e permisos necesarios.",
        "",
        "8. PROPIEDADE E USO DA PLATAFORMA",
        "A Plataforma mantén todos os dereitos sobre o software e sistema de venda e reserva de entradas.",
        "A Plataforma non responderá por incidencias que poidan repercutir negativamente na venda de entradas e que sexan debidas a causas alleas tales como caídas de servidores de Internet ou calquera outra causa de forza maior.",
        "",
        "9. PROTECCIÓN DE DATOS",
        "De conformidade co Regulamento (UE) 2016/679, relativo ao tratamento dos datos persoais (RGPD), ambas as Partes quedan informadas de maneira inequívoca e precisa de que os datos de carácter persoal que se faciliten no presente Contrato, así como calquera outro dato que sexa facilitado ao longo da relación establecida no mesmo, serán tratados con total confidencialidade e estarán destinados á xestión e ao adecuado cumprimento do presente Contrato.",
        "Se, por necesidades relacionadas coa celebración do EVENTO, fose necesario facilitar ao ORGANIZADOR datos persoais dos compradores ou asistentes, o ORGANIZADOR será debidamente identificado e informarase aos interesados sobre a finalidade para a que serán utilizados os seus datos.",
        "Unha vez realizada a cesión, o ORGANIZADOR será considerado Responsable do Tratamento para todos os efectos, comprometéndose a cumprir coa normativa aplicable en materia de protección de datos persoais e eximindo a plataforma de calquera responsabilidade derivada dos tratamentos realizados á marxe dos orixinados no marco do presente Contrato.",
        "",
        "10. DURACIÓN",
        "Este contrato é válido exclusivamente para o evento indicado e remata tras a súa finalización e liquidación.",
        "",
        "11. LEI APLICABLE",
        "Este contrato rexerase pola lexislación española."
    ])
    p.setFont("Helvetica", 11)

    bold_titles = [
        "REUNIDOS",
        "EXPOÑEN",
        "CLÁUSULAS",
        "1. OBXECTO DO CONTRATO",
        "2. ROL DA PLATAFORMA",
        "3. RESPONSABILIDADE DO ORGANIZADOR",
        "4. PAGOS E LIQUIDACIÓN",
        "5. CANCELACIÓNS E DEVOLUCIÓNS",
        "6. PROTECCIÓN E INDEMNIZACIÓN",
        "7. DATOS E VERACIDADE",
        "8. PROPIEDADE E USO DA PLATAFORMA",
        "9. PROTECCIÓN DE DATOS",
        "10. DURACIÓN",
        "11. LEI APLICABLE",
    ]
    def draw_footer():
        p.setFont("Helvetica", 8)
        # Tono máis apagado (gris claro)
        p.setFillColorRGB(0.65, 0.65, 0.65)
        p.drawCentredString(width/2, 30, "brasinda.com   |   Eventos únicos para xente única.")
        p.setFillColorRGB(0, 0, 0)

    def draw_header():
        draw_logo()
        # Título centrado
        p.setFont("Helvetica-Bold", 18)
        p.drawCentredString(width/2, height - 60, "Contrato de colaboración")


    salto_paxina_idx = None
    line_height = 18
    min_y = 80  # marxe inferior
    muted_color = (0.45, 0.45, 0.45)  # gris apagado para texto secundario
    last_line_end_x = None  # posición x onde rematou a última liña normal
    last_line_y = None
    for idx, line in enumerate(contrato_text):
        is_muted = line.startswith("__MUTED__")
        if is_muted:
            line = line[len("__MUTED__"):]
        wrapped = textwrap.wrap(line, width=max_width)
        for wline in wrapped:
            # Se non hai espazo suficiente, nova páxina
            if y < min_y:
                draw_footer()
                p.showPage()
                draw_header()
                y = height - 120
                last_line_end_x = None
            # Poñer títulos en negrita
            if wline.strip().upper() in [t.upper() for t in bold_titles]:
                p.setFont("Helvetica-Bold", 11)
            else:
                p.setFont("Helvetica", 11)
            if is_muted:
                # Texto secundario: a continuación da liña anterior, en gris apagado
                p.setFont("Helvetica", 9)
                p.setFillColorRGB(*muted_color)
                if last_line_end_x is not None and last_line_y is not None:
                    p.drawString(last_line_end_x + 8, last_line_y, wline)
                else:
                    p.drawString(60, y, wline)
                    y -= line_height
                p.setFillColorRGB(0, 0, 0)
                p.setFont("Helvetica", 11)
                continue  # non consume liña propia
            else:
                p.drawString(60, y, wline)
                from reportlab.pdfbase.pdfmetrics import stringWidth
                last_line_end_x = 60 + stringWidth(wline, "Helvetica", 11)
                last_line_y = y
            y -= line_height




    # Bloque de sinaturas ao final do contrato con nomes e datas reais
    # Reservar espazo suficiente, se non hai, crear nova páxina
    sinaturas_height = 180  # px aproximado para todo o bloque de sinaturas
    min_y = 80
    if y - sinaturas_height < min_y:
        draw_footer()
        p.showPage()
        draw_header()
        y = height - 120

    y -= 10
    p.setFont("Helvetica-Bold", 12)
    p.drawString(60, y, "SINATURAS")
    y -= 20
    p.setFont("Helvetica", 11)
    p.drawString(60, y, "En sinal de conformidade, ambas partes asinan o presente contrato:")
    y -= 28
    # Plataforma
    import random
    import string
    nome_plataforma = "Eventos Brasinda"

    # Colle datos reais do modelo Evento se existen
    data_actual = None
    if hasattr(evento, 'contrato_timestamp') and evento.contrato_timestamp:
        data_actual = evento.contrato_timestamp.strftime('%d/%m/%Y %H:%M:%S')
    else:
        data_actual = datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')

    ip = getattr(evento, 'contrato_ip', None) or organizador.get('ip', '---.---.---.---')
    navegador = getattr(evento, 'contrato_navegador', None) or organizador.get('navegador', '---')
    id_aceptacion = getattr(evento, 'contrato_uid', None) or organizador.get('id_aceptacion', ''.join(random.choices(string.ascii_uppercase, k=3)) + ''.join(random.choices(string.digits, k=4)))

    p.setFont("Helvetica-Bold", 11)
    p.drawString(60, y, "A Plataforma")
    y -= 18
    p.setFont("Helvetica", 11)
    p.drawString(80, y, f"Nome: {nome_plataforma}")
    y -= 18
    p.drawString(80, y, f"Data e hora: {data_actual}")
    y -= 18

    # Organizador
    nome_organizador = organizador.get('nome_organizador', '')
    p.setFont("Helvetica-Bold", 11)
    p.drawString(60, y, "O Organizador")
    y -= 18
    p.setFont("Helvetica", 11)
    p.drawString(80, y, f"Nome: {nome_organizador}")
    y -= 18
    p.drawString(80, y, f"Data e hora: {data_actual}")
    y -= 18

    # Axuste de liña para IP, Navegador e ID aceptación
    import textwrap
    def draw_wrapped(label, value, indent=80, max_width=90):
        wrapped_lines = textwrap.wrap(f"{label}: {value}", width=max_width)
        nonlocal y
        for wline in wrapped_lines:
            p.drawString(indent, y, wline)
            y -= 18

    draw_wrapped("IP", ip)
    draw_wrapped("Navegador", navegador)
    draw_wrapped("ID aceptación", id_aceptacion)
    y -= 10
    draw_footer()

    p.save()
    buffer.seek(0)
    # Nomear PDF como contrato_IDaceptacion.pdf
    import re
    id_aceptacion_limpio = re.sub(r'[^\w\-]+', '', str(id_aceptacion))
    filename = f"contrato_{id_aceptacion_limpio}.pdf"
    return buffer, filename
from io import BytesIO
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
import qrcode
from django.conf import settings

def _data_galego(valor):
    import datetime
    dias = ["luns", "martes", "mércores", "xoves", "venres", "sábado", "domingo"]
    meses = ["xaneiro", "febreiro", "marzo", "abril", "maio", "xuño", "xullo", "agosto", "setembro", "outubro", "novembro", "decembro"]
    data = None
    if isinstance(valor, str):
        try:
            data = datetime.datetime.fromisoformat(valor)
        except Exception:
            try:
                data = datetime.datetime.strptime(valor, "%Y-%m-%dT%H:%M:%S")
            except Exception:
                data = None
    elif isinstance(valor, datetime.datetime):
        data = valor
    if not data:
        return "Data descoñecida"
    return f"{dias[data.weekday()].capitalize()}, {data.day:02d} de {meses[data.month - 1]} de {data.year} ás {data.strftime('%H:%M')} h"


def _data_compra_galego(valor):
    import datetime
    from django.utils import timezone

    if not isinstance(valor, datetime.datetime):
        return "-"
    if timezone.is_aware(valor):
        valor = timezone.localtime(valor)
    meses = ["Xan", "Feb", "Mar", "Abr", "Mai", "Xuñ", "Xul", "Ago", "Set", "Out", "Nov", "Dec"]
    return f"{valor.day:02d} {meses[valor.month - 1]} {valor.year}, {valor.strftime('%H:%M')}"


def xerar_pdf_listado(evento, reservas):
    """
    Xera un PDF cun listado de entradas/invitacións, mostrando o nome do evento, data e lugar no heading.
    """
    from reportlab.platypus import Table, TableStyle
    from reportlab.lib import colors

    from reportlab.platypus import SimpleDocTemplate, Spacer, Paragraph
    from reportlab.lib.pagesizes import landscape
    from reportlab.pdfbase.pdfmetrics import stringWidth
    import os

    buffer = BytesIO()
    reservas = list(reservas)
    hai_respostas = any(r.pregunta1 or r.pregunta2 for r in reservas)
    pagesize = landscape(A4) if hai_respostas else A4
    width, height = pagesize
    left_margin = 40
    right_margin = 40
    top_margin = 40
    bottom_margin = 50
    header_height = 115

    def fit_centered(p, text, font, size, y, max_width):
        # Reduce o tamaño da letra e, se aínda non cabe, trunca con "…"
        while size > 7 and stringWidth(text, font, size) > max_width:
            size -= 0.5
        while len(text) > 1 and stringWidth(text, font, size) > max_width:
            text = text[:-2] + "…"
        p.setFont(font, size)
        p.drawCentredString(width / 2, y, text)

    def draw_header(p, doc):
        y = height - 60
        max_w = width - 2 * 120  # deixa libre a zona do logo

        logo_path = os.path.join(settings.BASE_DIR, "BACKEND", "organizador", "formato_email", "branding", "logo.png")
        if os.path.exists(logo_path):
            # Compoñer sobre fondo branco (a transparencia saía como fondo verde) e manter proporción
            from PIL import Image
            logo_img = Image.open(logo_path).convert("RGBA")
            logo_bg = Image.new("RGBA", logo_img.size, (255, 255, 255, 255))
            logo_bg.alpha_composite(logo_img)
            logo_img = logo_bg.convert("RGB")
            logo_h = 50
            logo_w = logo_h * logo_img.width / logo_img.height
            p.drawInlineImage(logo_img, 20, height - logo_h - 15, width=logo_w, height=logo_h)

        p.setFillColorRGB(0, 0, 0)
        fit_centered(p, str(evento.nome_evento), "Helvetica-Bold", 18, y, max_w)
        y -= 24

        data_galego = _data_galego(getattr(evento, "data_evento", None))
        fit_centered(p, data_galego, "Helvetica", 12, y, max_w)
        y -= 18

        lugar_text = f"{getattr(evento, 'localizacion', '') or ''}"
        if getattr(evento, "nota_lugar", None):
            lugar_text += f" ({evento.nota_lugar})"
        if lugar_text.strip():
            fit_centered(p, lugar_text, "Helvetica", 12, y, max_w)
            y -= 18

        nome_organizador = getattr(evento, "organizador", None)
        if nome_organizador:
            nome_organizador = getattr(nome_organizador, "nome", nome_organizador)
            p.setFillColorRGB(0.5, 0.5, 0.5)
            fit_centered(p, f"Organizador: {nome_organizador}", "Helvetica", 8, y, max_w)
            p.setFillColorRGB(0, 0, 0)

    def draw_footer(p, doc):
        p.setFont("Helvetica", 8)
        p.setFillColorRGB(0.4, 0.4, 0.4)
        p.drawCentredString(width / 2, 25, "brasinda.com")
        p.drawRightString(width - right_margin, 25, f"Páxina {p.getPageNumber()}")
        p.setFillColorRGB(0, 0, 0)

    def draw_first_page(p, doc):
        draw_header(p, doc)
        draw_footer(p, doc)

    cell = ParagraphStyle("cell", fontName="Helvetica", fontSize=9, leading=11, wordWrap="CJK")
    head = ParagraphStyle("head", parent=cell, fontName="Helvetica-Bold", fontSize=10, leading=12, textColor=colors.HexColor("#222222"))

    def esc(value):
        from xml.sax.saxutils import escape
        return escape(str(value))

    sen_plano = bool(reservas) and all(getattr(r, "zona", None) == "sen-plano" for r in reservas)
    # Índices das columnas Zona, Fila e Butaca, que non aplican sen plano
    ocultas = {1, 2, 3} if sen_plano else set()

    def filtrar(valores):
        return [v for i, v in enumerate(valores) if i not in ocultas]

    headers = filtrar(["Nº", "Zona", "Fila", "Butaca", "Nome", "Email", "Tipo", "Prezo", "Código", "Data de compra"])
    if hai_respostas:
        headers.append("Respostas")
    data = [[Paragraph(h, head) for h in headers]]
    for r in reservas:
        numero = r.numero_entrada if r.numero_entrada is not None else "-"
        zona = getattr(r, "zona", "") or "-"
        fila = getattr(r, "fila", "") or "-"
        butaca = getattr(r, "butaca", "") or "-"
        tipo = getattr(r, "tipo_reserva", "") or "-"
        if tipo == "invitacion":
            nome = getattr(r, "nome_titular", "") or getattr(evento.organizador, "nome_organizador", None) or getattr(evento.organizador, "nome", None) or getattr(evento.organizador, "username", None) or str(evento.organizador)
            email = getattr(r, "email", "") or getattr(evento.organizador, "email", "") or "-"
            prezo = "0 €"
        else:
            nome = getattr(r, "nome_titular", "") or "-"
            email = getattr(r, "email", "") or "-"
            prezo_val = getattr(r, "prezo_entrada", "")
            if prezo_val == "" or prezo_val is None:
                prezo = "0 €"
            else:
                try:
                    prezo_num = float(prezo_val)
                    if prezo_num % 1 == 0:
                        prezo = f"{int(prezo_num)} €"
                    else:
                        prezo = f"{prezo_num:.2f} €"
                except Exception:
                    prezo = f"{prezo_val} €"
        codigo = getattr(r, "codigo_validacion", "") or "-"
        data_compra = _data_compra_galego(getattr(r, "data_creacion", None))
        row = [Paragraph(esc(v), cell) for v in filtrar([numero, zona, fila, butaca, nome, email, tipo, prezo, codigo, data_compra])]
        if hai_respostas:
            respostas = []
            for pregunta, valores in ((r.pregunta1, r.resposta1), (r.pregunta2, r.resposta2)):
                if pregunta:
                    texto = f"{pregunta}: {', '.join(valores)}"
                    respostas.append(esc(texto).replace("\n", "<br/>"))
            row.append(Paragraph("<br/>".join(respostas) if respostas else "-", cell))
        data.append(row)

    total_width = width - left_margin - right_margin
    # Nº, Zona, Fila, Butaca, Nome, Email, Tipo, Prezo, Código, Data de compra
    proportions = filtrar([0.05, 0.08, 0.07, 0.10, 0.18, 0.21, 0.10, 0.08, 0.13, 0.20])
    if hai_respostas:
        proportions.append(0.30)
    suma = sum(proportions)
    col_widths = [p / suma * total_width for p in proportions]
    table = Table(data, colWidths=col_widths, repeatRows=1, splitInRow=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f7f7f7")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f6f8")]),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.HexColor("#e0e0e0")),
        ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#ededed")),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    doc = SimpleDocTemplate(
        buffer, pagesize=pagesize,
        leftMargin=left_margin, rightMargin=right_margin,
        topMargin=top_margin, bottomMargin=bottom_margin,
    )
    doc.build([Spacer(1, header_height), table], onFirstPage=draw_first_page, onLaterPages=draw_footer)
    buffer.seek(0)
    return buffer

def _debuxar_marca_auga(p, width, height, texto, cor, font_size=48):
    p.saveState()
    p.setFont("Helvetica-Bold", font_size)
    p.setFillColorRGB(*cor)
    p.setStrokeColorRGB(*cor)
    try:
        p.setFillAlpha(0.18)
        p.setStrokeAlpha(0.18)
    except AttributeError:
        pass
    p.setLineWidth(1)
    p.translate(width / 2, height / 2)
    p.rotate(45)
    p.drawCentredString(0, 0, texto)
    p.restoreState()


def xerar_pdf_entrada(reserva, evento, tipo_pdf="entrada"):
    print(f"[DEBUG] xerar_pdf_entrada called for reserva id: {getattr(reserva, 'id', None)}, evento id: {getattr(evento, 'id', None)}, tipo_pdf: {tipo_pdf}")
    buffer = BytesIO()
    from reportlab.lib.pagesizes import A6
    p = canvas.Canvas(buffer, pagesize=A6)
    width, height = A6

    import os


    # --- NOVO DESEÑO CENTRADO, QR ARRIBA, LOGO ESQUERDA, ICONOS, PREZO, ORGANIZADOR, CIF/NIF ---
    from PIL import Image
    import os
    # Definir icon_path e draw_icon_with_white_bg antes de calquera uso
    icon_dir = os.path.join(settings.BASE_DIR, "BACKEND", "eventos", "plantilla_email", "icons")
    def icon_path(name):
        return os.path.join(icon_dir, name)
    def draw_icon_with_white_bg(p, icon_path, x, y, w, h):
        if os.path.exists(icon_path):
            img = Image.open(icon_path)
            if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
                bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
                bg.paste(img, mask=img.split()[-1])
                img = bg.convert("RGB")
            p.drawInlineImage(img, x, y, w, h)

    # Logo brasinda pequeno arriba esquerda
    logo_path = os.path.join(settings.BASE_DIR, "BACKEND", "organizador", "formato_email", "branding", "logo.png")
    if os.path.exists(logo_path):
        logo_img = Image.open(logo_path).convert("RGBA")
        logo_bg = Image.new("RGBA", logo_img.size, (255, 255, 255, 255))
        logo_bg.alpha_composite(logo_img)
        logo_img = logo_bg.convert("RGB")
        logo_h = 40
        logo_w = logo_h * logo_img.width / logo_img.height  # manter proporción
        p.drawInlineImage(logo_img, 8, height - logo_h - 8, width=logo_w, height=logo_h)


    # nome titular centrado arriba, xusto encima do QR code
    nome_titular = reserva.nome_titular or reserva.email
    p.setFont("Helvetica", 8)
    p.setFillColorRGB(0.2, 0.2, 0.2)
    p.drawCentredString(width/2, height - 12, nome_titular)
    # Email do titular centrado xusto debaixo
    email_header = reserva.email if hasattr(reserva, 'email') and reserva.email else None
    if email_header:
        p.setFont("Helvetica", 8)
        p.setFillColorRGB(0.2, 0.2, 0.2)
        p.drawCentredString(width/2, height - 22, email_header)
    if reserva.numero_entrada is not None:
        p.setFont("Helvetica-Bold", 9)
        p.drawRightString(width - 18, height - 40, f"Entrada Nº {reserva.numero_entrada}")
    # Texto brasinda.com na marxe dereita, centrado verticalmente e rotado 90 grados
    p.saveState()
    p.setFont("Helvetica", 8)
    p.setFillColorRGB(0.2, 0.2, 0.2)
    text = "brasinda.com"
    text_width = p.stringWidth(text, "Helvetica", 8)
    margin_right = 10
    p.translate(width - margin_right, height / 2 - text_width / 2)
    p.rotate(90)
    p.drawString(0, 0, text)
    p.restoreState()
    p.setFillColorRGB(0, 0, 0)

    # Mostrar watermark dependendo do tipo de entrada e estado do pago
    tipo_gestion = getattr(evento, "tipo_gestion_entrada", None)
    if tipo_gestion is None:
        tipo_gestion = getattr(evento, "tipo_gestion", None)
    if tipo_gestion is not None:
        tipo_gestion = str(tipo_gestion).strip().lower()
    procedemento_cobro_manual = getattr(reserva, "procedimiento_cobro_manual", None)
    if procedemento_cobro_manual is None:
        procedemento_cobro_manual = getattr(evento, "procedimiento_cobro_manual", None)

    is_invitacion = str(getattr(reserva, "tipo_reserva", "")).strip().lower() == "invitacion"
    is_paga_en_pagina = tipo_gestion in ("pagina", "a través da páxina")
    is_de_balde = tipo_gestion == "gratis"
    show_non_pagado = (
        tipo_gestion == "manual" or
        tipo_gestion == "a través do organizador" or
        tipo_gestion == "organizador" or
        bool(procedemento_cobro_manual)
    )
    show_pagado = is_paga_en_pagina

    if is_invitacion or is_de_balde or show_non_pagado or show_pagado:
        if is_invitacion:
            cor = (0.1, 0.35, 0.65)
        elif is_de_balde:
            cor = (0.15, 0.55, 0.55)
        elif show_pagado:
            cor = (0.15, 0.55, 0.15)
        else:
            cor = (0.65, 0.1, 0.1)
        if is_invitacion:
            watermark_text = "Invitación"
        elif is_de_balde:
            watermark_text = "De Balde"
        else:
            watermark_text = "Pagado" if show_pagado else "Non pagada"
        _debuxar_marca_auga(p, width, height, watermark_text, cor)

    # Reducir marxe superior para subir o texto
    y = height - 24  # Máis preto do header

    # QR arriba centrado
    qr_data = getattr(reserva, "codigo_validacion", None) or "-"
    qr_img = qrcode.make(qr_data)
    if not isinstance(qr_img, Image.Image):
        qr_img = qr_img.convert("RGB")
    qr_size = 90
    qr_x = (width - qr_size) / 2
    qr_y = y - qr_size
    p.drawInlineImage(qr_img, qr_x, qr_y, qr_size, qr_size)
    y = qr_y - 18

    # --- NOVO: centrado, maior tamaño, máis interlineado ---
    center_x = width / 2
    # Código de validación centrado
    if getattr(reserva, "codigo_validacion", None):
        p.setFont("Helvetica-Bold", 18)
        p.setFillColorRGB(0.2, 0.2, 0.2)
        p.drawCentredString(center_x, y, f"{reserva.codigo_validacion}")
        y -= 26  # REDUCIR marxe para subir nome_evento

    # Nome do evento centrado (máis pequeno)
    p.setFont("Helvetica-Bold", 13)
    p.setFillColorRGB(0, 0, 0)
    p.drawCentredString(center_x, y, evento.nome_evento)
    y -= 1  # menos espazo tras nome
    # Engadir unha liña horizontal lixeira entre nome_evento e Zona
    line_y = y - 4
    p.setStrokeColorRGB(0.85, 0.85, 0.85)
    p.setLineWidth(1)
    p.line(32, line_y, width - 32, line_y)
    p.setStrokeColorRGB(0, 0, 0)
    y -= 25  # máis espazo tras nome_evento para a liña horizontal

    zona = getattr(reserva, "zona", None)
    fila = getattr(reserva, "fila", None)
    butaca = getattr(reserva, "butaca", None)

    # Zona, Fila, Butaca: centrados, valor en negrita, con iconos se existen
    icon_size = 20
    icon_gap = 12
    text_gap = 28
    y += 2  # manter o bloque de Zona algo máis preto da liña, sen solapalo
    def draw_centered_label_value(y, icon_filename, label, value):
        # icon_filename: icono a mostrar á esquerda (ou None)
        # label: string, value: string
        total_text = f"{label}: "
        # Medidas para centrar
        icon_w = icon_size if icon_filename else 0
        icon_margin = icon_gap if icon_filename else 0
        font_size = 15
        p.setFont("Helvetica", font_size)
        label_width = p.stringWidth(total_text, "Helvetica", font_size)
        value_width = p.stringWidth(str(value), "Helvetica-Bold", font_size)
        total_width = icon_w + icon_margin + label_width + value_width
        x_start = (width - total_width) / 2
        # Icono
        if icon_filename and os.path.exists(icon_filename):
            draw_icon_with_white_bg(p, icon_filename, x_start, y, icon_size, icon_size)
            x_text = x_start + icon_size + icon_gap
        else:
            x_text = x_start
        # Label
        p.setFont("Helvetica", font_size)
        p.drawString(x_text, y, f"{label}: ")
        # Valor en negrita
        p.setFont("Helvetica-Bold", font_size)
        p.drawString(x_text + label_width, y, str(value) if value else "-")

    # Mostrar Zona, Fila, Butaca só se zona != 'sen-plano'
    if zona and zona != 'sen-plano':
        icon_zona = icon_path("zona.png")
        draw_centered_label_value(y, icon_zona, "Zona", zona)
        y -= text_gap
        icon_fila = icon_path("fila.png")
        draw_centered_label_value(y, icon_fila, "Fila", fila)
        y -= text_gap
        icon_butaca = icon_path("seat.png")
        draw_centered_label_value(y, icon_butaca, "Butaca", butaca)
        y -= text_gap
        # Liña horizontal lixeira
        x_icon = 18
        p.setStrokeColorRGB(0.8, 0.8, 0.8)
        p.setLineWidth(0.7)
        p.line(x_icon, y + text_gap // 2, width - x_icon, y + text_gap // 2)
        p.setStrokeColorRGB(0, 0, 0)
        y -= 6

    # Datos principais centrados con iconos, organizador abaixo esquerda sen icono
    # ...existing code...

    # Data e lugar centrados con iconos
    import datetime
    dias = ["luns", "martes", "mércores", "xoves", "venres", "sábado", "domingo"]
    meses = ["xaneiro", "febreiro", "marzo", "abril", "maio", "xuño", "xullo", "agosto", "setembro", "outubro", "novembro", "decembro"]
    data_evento_val = getattr(evento, "data_evento", None)
    data = None
    if isinstance(data_evento_val, str):
        try:
            data = datetime.datetime.fromisoformat(data_evento_val)
        except Exception:
            try:
                data = datetime.datetime.strptime(data_evento_val, "%Y-%m-%dT%H:%M:%S")
            except Exception:
                data = None
    elif isinstance(data_evento_val, datetime.datetime):
        data = data_evento_val
    # Converter a hora local se é aware
    try:
        from django.utils import timezone
        if data and timezone.is_aware(data):
            data = timezone.localtime(data)
    except ImportError:
        pass
    icon_size = 18
    icon_gap = 10
    text_gap = 26
    def draw_icon_and_text_left(icon_filename, text, y, font_size=13):
        icon = icon_path(icon_filename)
        x_icon = 18
        draw_icon_with_white_bg(p, icon, x_icon, y - 2, icon_size, icon_size)
        p.setFont("Helvetica", font_size)
        p.drawString(x_icon + icon_size + icon_gap, y, text)

    if data:
        dia_semana = dias[data.weekday()]
        mes = meses[data.month - 1]
        data_galego = f"{dia_semana.capitalize()}, {data.day:02d} de {mes} de {data.year}"
        draw_icon_and_text_left("calendar.png", data_galego, y, font_size=12)
        y -= text_gap
        hora_galego = data.strftime('%H:%M')
        draw_icon_and_text_left("clock.png", f"{hora_galego} h", y, font_size=12)
        y -= text_gap
    else:
        draw_icon_and_text_left("calendar.png", "Data descoñecida", y, font_size=12)
        y -= text_gap

    # Lugar e nota_lugar: calcular canto ocupa e logo fixar y_prezo sempre xusto debaixo
    lugar_text = f"{evento.localizacion}"
    nota_lugar = getattr(evento, "nota_lugar", None)
    from reportlab.pdfbase.pdfmetrics import stringWidth
    import textwrap
    main_font = "Helvetica"
    main_size = 10
    nota_font = "Helvetica"
    nota_bold_font = "Helvetica-Bold"
    nota_size = 10
    x_icon = 18
    icon_size = 18
    icon_gap = 10
    x_text = x_icon
    x_text_nota = x_icon + icon_size + icon_gap  # aliñar coa localizacion_str
    max_width = width - x_text - 18
    y_lugar = y
    if nota_lugar:
        localizacion_str = lugar_text
        nota_str = f"{nota_lugar}"
        first_line = localizacion_str + " (" + nota_str + ")"
        if stringWidth(first_line, main_font, main_size) <= max_width:
            draw_icon_and_text_left("location.png", localizacion_str, y_lugar, font_size=main_size)
            y_lugar -= main_size + 1
            p.setFillColorRGB(0.2, 0.2, 0.2)
            p.setFont(nota_bold_font, nota_size)
            p.drawString(x_text_nota, y_lugar, "Nota:")
            nota_offset = stringWidth("Nota:", nota_bold_font, nota_size)
            p.setFont(nota_font, nota_size)
            p.drawString(x_text_nota + nota_offset + 2, y_lugar, str(nota_lugar))
            p.setFillColorRGB(0, 0, 0)
            y_lugar -= nota_size + 2
        else:
            draw_icon_and_text_left("location.png", localizacion_str, y_lugar, font_size=main_size)
            y_lugar -= main_size + 1
            p.setFillColorRGB(0.2, 0.2, 0.2)
            nota_lines = textwrap.wrap(nota_str, width=round(max_width // (nota_size * 0.5)))
            for i, nline in enumerate(nota_lines):
                if nline.startswith("Nota:"):
                    p.setFont(nota_bold_font, nota_size)
                    p.drawString(x_text_nota, y_lugar, "Nota:")
                    nota_offset = stringWidth("Nota:", nota_bold_font, nota_size)
                    p.setFont(nota_font, nota_size)
                    p.drawString(x_text_nota + nota_offset + 2, y_lugar, nline[5:].lstrip())
                else:
                    p.setFont(nota_font, nota_size)
                    p.drawString(x_text_nota, y_lugar, nline)
                y_lugar -= nota_size + 1
            p.setFillColorRGB(0, 0, 0)
            y_lugar -= 2
    else:
        draw_icon_and_text_left("location.png", lugar_text, y_lugar, font_size=12)
        y_lugar -= 18  # Mantén o mesmo interliñado que entre data, hora, etc.

    # Fixar y para o prezo sempre a unha distancia constante debaixo do bloque de lugar/nota
    MARXE_EXTRA_PREZO = 22  # px extra de separación visual (máis espazo vertical)
    y = y_lugar - MARXE_EXTRA_PREZO

    # Prezo
    prezo_evento = getattr(evento, "prezo_recibe_organizador", None)
    gastos_xestion = getattr(evento, "gastos_xestion", None)
    prezo_pvp = getattr(evento, "prezo_venta", None)
    tipo_gestion = getattr(evento, "tipo_gestion_entrada", None)
    forma_pago = getattr(evento, "forma_pago", None)
    # Preferir o procedemento_cobro_manual da reserva se existe, senón do evento
    procedemento_cobro_manual = getattr(reserva, "procedemento_cobro_manual", None)
    if procedemento_cobro_manual is None:
        procedemento_cobro_manual = getattr(evento, "procedimiento_cobro_manual", None)
    if is_invitacion:
        y -= 2
        icon_coin = icon_path("coin.png")
        icon_coin_size = 18
        x_icon = 18
        y_icon = y + 10
        x_prezo = x_icon + icon_coin_size + 10
        y_prezo = y_icon + (icon_coin_size // 2) - 6
        if os.path.exists(icon_coin):
            draw_icon_with_white_bg(p, icon_coin, x_icon, y_icon, icon_coin_size, icon_coin_size)
        p.setFont("Helvetica-Bold", 12)
        p.setFillColorRGB(0.15, 0.15, 0.15)
        p.drawString(x_prezo, y_prezo, "0 €")
        p.setFillColorRGB(0, 0, 0)
    elif prezo_pvp is not None and prezo_pvp > 0:
        # Engadir só un pequeno espazo antes do prezo
        y -= 2  # Subir o prezo e o pago máis arriba
        # Calcular desglose se corresponde
        desglose_str = None
        if prezo_evento is not None and gastos_xestion is not None:
            try:
                base = float(prezo_evento)
                pct = float(gastos_xestion)
                if base == 0 or pct == 0 or tipo_gestion == "a través do organizador":
                    desglose_str = None
                else:
                    importe_gastos = prezo_pvp-prezo_evento 
                    gastos_str = str(int(importe_gastos)) if float(importe_gastos) == int(importe_gastos) else (f"{importe_gastos:.2f}")
                    desglose_str = f"→ {prezo_evento} € + {gastos_str} € xestión"
            except Exception:
                desglose_str = "→ Desglose non dispoñible"
        # Construír a liña de prezo e desglose xuntos
        # Debuxar icono coin.png diante do prezo
        icon_coin = icon_path("coin.png")
        icon_coin_size = 18
        x_icon = 18
        # Subimos ambos: icono e texto 10px máis arriba do valor actual
        y_icon = y + 10
        # Aliñar á mesma vertical que lugar, data e hora
        x_prezo = x_icon + icon_coin_size + 10  # Só 10px de separación, igual que outros campos
        y_prezo = y_icon + (icon_coin_size // 2) - 6  # 6 é axuste visual para fonte 12
        if os.path.exists(icon_coin):
            draw_icon_with_white_bg(p, icon_coin, x_icon, y_icon, icon_coin_size, icon_coin_size)
        p.setFont("Helvetica-Bold", 12)
        p.setFillColorRGB(0.15, 0.15, 0.15)
        prezo_text = f"{prezo_pvp} €"
        p.drawString(x_prezo, y_prezo, prezo_text)
        x_actual = x_prezo + p.stringWidth(prezo_text, "Helvetica-Bold", 12)
        y = y_icon  # Manter y para o resto do layout
        if desglose_str:
            p.setFont("Helvetica", 10)
            p.drawString(x_actual + 8, y, desglose_str)
        p.setFillColorRGB(0, 0, 0)
        y -= 2  # Espazo mínimo tras prezo antes de 'Pago'
        # Mostrar 'Forma de pago:' en negrita antes do procedemento_cobro_manual se existe
        if procedemento_cobro_manual:
            y -= 10  # Baixa o texto de pago para separalo do prezo
            x_pago = 18
            p.setFont("Helvetica-Bold", 10)
            p.setFillColorRGB(0.2, 0.2, 0.2)
            pago_label = "Pago:"
            p.drawString(x_pago, y, pago_label)
            x_valor = x_pago + p.stringWidth(pago_label, "Helvetica-Bold", 10) + 3
            p.setFont("Helvetica", 10)
            from reportlab.pdfbase.pdfmetrics import stringWidth
            import textwrap
            # Primeira liña: ao lado de 'Forma de pago:'
            max_width_valor = width - x_valor - 18
            proc_text = str(procedemento_cobro_manual)
            chars_per_line_valor = max(int(max_width_valor // 4), 10)
            proc_lines = textwrap.wrap(proc_text, width=chars_per_line_valor)
            if proc_lines:
                p.drawString(x_valor, y, proc_lines[0])
                # Se hai máis liñas, debuxar cada unha máis abaixo, sen baixar o bloque enteiro
                if len(proc_lines) > 1:
                    x_left = 18
                    max_width_left = width - x_left - 18
                    chars_per_line_left = max(int(max_width_left // 4), 10)
                    resto = ' '.join(proc_lines[1:])
                    resto_lines = textwrap.wrap(resto, width=chars_per_line_left)
                    y_proc = y  # gardar a posición actual
                    for line in resto_lines:
                        y_proc -= 12
                        p.drawString(x_left, y_proc, line)
            p.setFillColorRGB(0, 0, 0)
            y -= text_gap - 5
    else:
        # Só texto, sen icono euro
        p.setFont("Helvetica-Bold", 12)
        p.setFillColorRGB(0.15, 0.15, 0.15)
        p.drawString(18, y, "Gratis")
        p.setFillColorRGB(0, 0, 0)
        y -= text_gap - 4
        # Mostrar forma de pago e procedemento cobro manual se xestión polo organizador e existen
        if tipo_gestion == "a través do organizador":
            if forma_pago:
                y += 10  # Sube máis cerca do texto anterior
                p.setFont("Helvetica", 11)
                p.setFillColorRGB(0.2, 0.2, 0.2)
                p.drawString(18, y, f"Forma de pago: {forma_pago}")
                y -= text_gap - 8
            if procedemento_cobro_manual:
                y += 10  # Sube máis cerca do texto anterior
                p.setFont("Helvetica", 10)
                p.setFillColorRGB(0.2, 0.2, 0.2)
                p.drawString(18, y, f"Procedemento cobro manual: {procedemento_cobro_manual}")
                y -= text_gap - 10

    # Footer: Organizador e CIF/NIF centrado abaixo
    org = getattr(evento, "organizador", None)
    tipo_org = getattr(org, "tipo_organizador", None) or ""
    if tipo_org.lower() == "particular":
        nome_organizador = getattr(org, "nome_organizador", None) or "-"
    else:
        nome_organizador = getattr(org, "nome_empresa", None) or getattr(org, "nome_organizador", None) or "-"
    nif_organizador = getattr(org, "nif_cif", None) or getattr(org, "cif", None) or getattr(org, "nif", None) or "-"
    footer_text = f"Organizador: {nome_organizador} | NIF: {nif_organizador}"
    p.setFont("Helvetica", 8)
    p.setFillColorRGB(0.4, 0.4, 0.4)
    p.drawCentredString(width/2, 15, footer_text)
    p.setFillColorRGB(0, 0, 0)


    # --- Páxina 2: termos de uso ---
    p.showPage()
    # Header igual que na primeira páxina
    
    # nome titular centrado arriba, xusto encima do QR code
    nome_titular = reserva.nome_titular or reserva.email
    p.setFont("Helvetica", 8)
    p.setFillColorRGB(0.2, 0.2, 0.2)
    p.drawCentredString(width/2, height - 12, nome_titular)
    # Email do titular centrado xusto debaixo
    email_header = reserva.email if hasattr(reserva, 'email') and reserva.email else None
    if email_header:
        p.setFont("Helvetica", 8)
        p.setFillColorRGB(0.2, 0.2, 0.2)
        p.drawCentredString(width/2, height - 22, email_header)
    p.setFillColorRGB(0, 0, 0)
    y = height - 52  # Máis espazo baixo o header (antes era -30)
    p.setFont("Helvetica-Bold", 13)
    p.setFillColorRGB(0.2, 0.2, 0.2)
    p.drawString(18, y, "Condicións de uso:")
    y -= 22
    p.setFont("Helvetica", 10)
    p.setFillColorRGB(0.2, 0.2, 0.2)
    import textwrap
    terms = [
        "1. O uso desta entrada implica a aceptación das condicións de compra dispoñibles en brasinda.com.",
        "2. Puntualidade xa que ao mellor despois non te deixan entrar.",
        "3. Queda prohibida a súa reventa ou duplicidade.",
        "4. Ao entrar ó recinto pode estar suxeito a un rexistro, así que lembra deixar os obxetos perigosos na casa",
        "5. A organización resérvase o dereito de admisión.",
        "6. Nos eventos teatrais ou musicais, non se pode gravar, fotografiar ou filmar sen autorización do Organizador.",
        "7. Non se admiten cambios nin devolucións salvo cancelación do evento.",
        "8. Conserva a entrada durante todo o evento.",
        "9. A perda ou deterioro da entrada non será responsabilidade da organización.",
    ]
    max_width_chars = 60
    for t in terms:
        wrapped_lines = textwrap.wrap(t, width=max_width_chars)
        for wline in wrapped_lines:
            if y < 30:
                p.showPage()
                # Header en cada nova páxina
                p.setFont("Helvetica", 8)
                p.setFillColorRGB(0.2, 0.2, 0.2)
                p.drawCentredString(width/2, height - 12, "brasinda.com")
                if email_header:
                    p.setFont("Helvetica", 8)
                    p.setFillColorRGB(0.2, 0.2, 0.2)
                    p.drawCentredString(width/2, height - 22, email_header)
                    p.setFillColorRGB(0, 0, 0)
                else:
                    p.setFillColorRGB(0, 0, 0)
                y = height - 52  # Máis espazo baixo o header
            p.drawString(18, y, wline)
            y -= 15

    # Footer na páxina de termos centrado
    p.setFont("Helvetica", 8)
    p.setFillColorRGB(0.4, 0.4, 0.4)
    p.drawCentredString(width/2, 15, footer_text)

    p.save()
    buffer.seek(0)
    return buffer


from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from django.conf import settings
import os
from datetime import date


def xerar_pdf_factura(evento, organizador, comision, comision_iva, numero_factura):
    """
    Xera unha factura PDF simple para comisión de ticketing.
    """

    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    _debuxar_marca_auga(p, width, height, "Pagada", (0.1, 0.35, 0.65), font_size=80)

    y = height - 60

    # ======================
    # LOGO
    # ======================
    logo_path = os.path.join(
        settings.BASE_DIR,
        "BACKEND",
        "organizador",
        "formato_email",
        "branding",
        "logo.png"
    )

    if os.path.exists(logo_path):
        from PIL import Image
        logo_img = Image.open(logo_path).convert("RGBA")
        logo_bg = Image.new("RGBA", logo_img.size, (255, 255, 255, 255))
        logo_bg.alpha_composite(logo_img)
        logo_img = logo_bg.convert("RGB")
        logo_h = 60
        logo_w = logo_h * logo_img.width / logo_img.height
        p.drawInlineImage(logo_img, 10, height - 75, width=logo_w, height=logo_h)

    # ======================
    # TÍTULO FACTURA
    # ======================
    p.setFont("Helvetica-Bold", 18)
    p.drawCentredString(width / 2, y, "FACTURA")
    y -= 30

    p.setFont("Helvetica", 10)
    p.drawCentredString(width / 2, y, f"Nº factura: {numero_factura}")
    y -= 20

    p.drawCentredString(width / 2, y, f"Data: {date.today().strftime('%d/%m/%Y')}")
    y -= 40

    # ======================
    # DATOS EMISOR (TI)
    # ======================
    p.setFont("Helvetica-Bold", 12)
    p.drawString(40, y, "EMISOR:")
    y -= 15

    p.setFont("Helvetica", 10)
    p.drawString(40, y, "Nome: Francisco Álvarez González (Brasinda - Eventos)")
    y -= 15
    p.drawString(40, y, "NIF: 34628886V")
    y -= 15
    p.drawString(40, y, "Enderezo: Estrada de Castela N151 32600 Verín (Ourense)")
    y -= 30

    # ======================
    # DATOS RECEPTOR (ORGANIZADOR)
    # ======================
    p.setFont("Helvetica-Bold", 12)
    p.drawString(40, y, "RECEPTOR:")
    y -= 15

    p.setFont("Helvetica", 10)
    p.drawString(40, y, f"Nome: {organizador.nome}")
    y -= 15
    p.drawString(40, y, f"Apelidos: {organizador.apelidos}")
    y -= 15
    p.drawString(40, y, f"NIF: {organizador.nif}")
    y -= 15
    p.drawString(40, y, f"Enderezo: {organizador.enderezo}")
    y -= 30

    # ======================
    # DESCRICIÓN
    # ======================
    p.setFont("Helvetica-Bold", 12)
    p.drawString(40, y, "CONCEPTO:")
    y -= 15

    p.setFont("Helvetica", 10)
    p.drawString(40, y, f"Servizo para a xestión da venda de entradas - {evento.nome_evento}")
    y -= 30

    # ======================
    # IMPORTES
    # ======================
    base = comision
    iva = round(base * 0.21, 2)
    gastos_xestion_iva = comision_iva

    p.setFont("Helvetica-Bold", 12)
    p.drawString(40, y, "IMPORTES:")
    y -= 20

    p.setFont("Helvetica", 10)
    p.drawString(40, y, f"Base impoñible: {base:.2f} €")
    y -= 15
    p.drawString(40, y, f"IVE (21%): {iva:.2f} €")
    y -= 15

    p.setFont("Helvetica-Bold", 10)
    p.drawString(40, y, f"TOTAL: {gastos_xestion_iva:.2f} €")

    # ======================
    # Footer
    # ======================

    p.setFont("Helvetica", 8)
    # Tono máis apagado (gris claro)
    p.setFillColorRGB(0.65, 0.65, 0.65)
    p.drawCentredString(width/2, 30, "brasinda.com   |   Eventos únicos para xente única.")
    p.setFillColorRGB(0, 0, 0)

    # ======================
    # FINALIZAR PDF
    # ======================
    p.showPage()
    p.save()

    buffer.seek(0)
    return buffer
