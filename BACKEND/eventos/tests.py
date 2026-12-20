import base64
import json
import tempfile
from datetime import datetime, timedelta
from decimal import Decimal
from io import BytesIO
from unittest.mock import Mock, patch
from types import SimpleNamespace
from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.http import QueryDict
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from PyPDF2 import PdfReader
from PyPDF2.generic import ContentStream
from PIL import Image

from .models import Evento, ReservaButaca
from .serializers import EventoSerializer
from .utils_pdf import xerar_pdf_contrato, xerar_pdf_entrada, xerar_pdf_factura


class TotaisEventoTests(TestCase):
    def setUp(self):
        organizador = get_user_model().objects.create_user(
            username="totais-org", email="totais@example.com", password="test"
        )
        self.evento = Evento.objects.create(
            organizador=organizador,
            tipo_evento="Concerto",
            nome_evento="Evento",
            descripcion_evento="Descrición",
            data_evento=timezone.now() + timedelta(days=30),
            prezo_recibe_organizador=Decimal("10.00"),
            prezo_venta=Decimal("12.00"),
            gastos_xestion=Decimal("5.00"),
        )

    def test_confirmed_sales_totals_survive_event_save(self):
        from .views import _actualizar_contadores_evento

        for zona, prezo, estado, tipo in (
            ("a", "80.00", ReservaButaca.ESTADO_CONFIRMADO, ReservaButaca.TIPO_RESERVA_VENTA),
            ("b", "120.00", ReservaButaca.ESTADO_CONFIRMADO, ReservaButaca.TIPO_RESERVA_VENTA),
            ("c", "100.00", ReservaButaca.ESTADO_TEMPORAL, ReservaButaca.TIPO_RESERVA_VENTA),
            ("d", "100.00", ReservaButaca.ESTADO_CONFIRMADO, ReservaButaca.TIPO_RESERVA_INVITACION),
        ):
            ReservaButaca.objects.create(
                evento=self.evento, zona=zona, prezo_pvp=Decimal(prezo), estado=estado,
                tipo_reserva=tipo,
            )
        _actualizar_contadores_evento(self.evento)
        self.evento.save()
        self.evento.refresh_from_db()
        self.assertEqual(self.evento.total_dinheiro_recadado, Decimal("200.00"))
        self.assertEqual(self.evento.total_gastos_xestion, Decimal("10.00"))
        self.assertEqual(self.evento.total_gastos_xestion_iva, Decimal("12.10"))
        self.assertEqual(self.evento.total_a_pagar_ao_organizador, Decimal("187.90"))

    def test_changing_fee_recalculates_totals_even_with_update_fields(self):
        Evento.objects.filter(pk=self.evento.pk).update(total_dinheiro_recadado=Decimal("200.00"))
        self.evento.refresh_from_db()
        self.evento.gastos_xestion = Decimal("8.00")
        self.evento.save(update_fields=["gastos_xestion"])
        self.evento.refresh_from_db()
        self.assertEqual(self.evento.total_dinheiro_recadado, Decimal("200.00"))
        self.assertEqual(self.evento.total_gastos_xestion, Decimal("16.00"))
        self.assertEqual(self.evento.total_gastos_xestion_iva, Decimal("19.36"))
        self.assertEqual(self.evento.total_a_pagar_ao_organizador, Decimal("180.64"))

    def test_zero_fee_and_missing_ticket_prices(self):
        self.evento.prezo_venta = None
        self.evento.prezo_recibe_organizador = None
        self.evento.total_dinheiro_recadado = Decimal("200.00")
        self.evento.gastos_xestion = Decimal("0.00")
        self.evento.save()
        self.evento.refresh_from_db()
        self.assertEqual(self.evento.total_gastos_xestion, Decimal("0.00"))
        self.assertEqual(self.evento.total_gastos_xestion_iva, Decimal("0.00"))
        self.assertEqual(self.evento.total_a_pagar_ao_organizador, Decimal("200.00"))

    def test_thank_you_email_shows_amount_payable_to_organizer(self):
        from .admin import enviar_email_agradecemento

        self.evento.tipo_gestion_entrada = Evento.TIPO_ENTRADA_PAGINA
        self.evento.total_dinheiro_recadado = Decimal("200.00")
        self.evento.codigo_factura = "BRA-TEST"
        self.evento.save()
        self.evento.refresh_from_db()

        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            with patch("eventos.admin.xerar_pdf_factura", return_value=BytesIO(b"pdf")), patch(
                "eventos.admin.resend.Emails.send"
            ) as send_email:
                enviar_email_agradecemento(Mock(), Mock(), [self.evento])

        html = send_email.call_args.args[0]["html"].replace(",", ".")
        self.assertIn(">187.90 €</span>", html)

    def test_admin_thank_you_action_generates_invoice_with_organizer_surname(self):
        organizador = self.evento.organizador
        organizador.nome_organizador = "Maria"
        organizador.apelidos_organizador = "Garcia Lopez"
        organizador.nif_cif = "12345678A"
        organizador.enderezo_fiscal = "Rua Principal"
        organizador.is_staff = True
        organizador.is_superuser = True
        organizador.save()
        self.evento.tipo_gestion_entrada = Evento.TIPO_ENTRADA_PAGINA
        self.evento.codigo_factura = "BRA-TEST"
        self.evento.save()
        self.client.force_login(organizador)

        with tempfile.TemporaryDirectory() as media_root, override_settings(
            MEDIA_ROOT=media_root,
            DEFAULT_FILE_STORAGE="django.core.files.storage.FileSystemStorage",
        ), patch("eventos.admin.resend.Emails.send") as send_email:
            response = self.client.post(reverse("admin:eventos_evento_changelist"), {
                "action": "enviar_email_agradecemento",
                "_selected_action": [self.evento.pk],
            })
            self.assertEqual(response.status_code, 302)
            self.evento.refresh_from_db()
            self.assertTrue(self.evento.evento_envio_email_agradecemento_cobro)
            with self.evento.factura_pdf.open("rb") as saved_pdf:
                pdf_bytes = saved_pdf.read()
            attachment = send_email.call_args.args[0]["attachments"][0]
            self.assertEqual(base64.b64decode(attachment["content"]), pdf_bytes)
            text = PdfReader(BytesIO(pdf_bytes)).pages[0].extract_text()
            for value in ("Maria", "Garcia Lopez", "12345678A", "Rua Principal"):
                self.assertIn(value, text)


class RecordatorioCompraTests(TestCase):
    def setUp(self):
        organizador = get_user_model().objects.create_user(
            username="recordatorio-org", email="recordatorio-org@example.com", password="test"
        )
        self.evento = Evento.objects.create(
            organizador=organizador,
            tipo_evento="Concerto",
            nome_evento="Evento",
            descripcion_evento="Descrición",
            data_evento=timezone.now() + timedelta(days=30),
            entradas_venta=10,
        )

    def test_sends_reminder_to_temporary_and_confirmed_reservations(self):
        temporal = ReservaButaca.objects.create(
            evento=self.evento, zona="temporal", estado=ReservaButaca.ESTADO_TEMPORAL,
            email="buyer@example.com", lugar_entrada="Porta principal",
        )
        confirmada = ReservaButaca.objects.create(
            evento=self.evento, zona="confirmada", estado=ReservaButaca.ESTADO_CONFIRMADO,
            email="buyer@example.com", lugar_entrada="Porta principal",
        )
        cancelada = ReservaButaca.objects.create(
            evento=self.evento, zona="cancelada", estado=ReservaButaca.ESTADO_CANCELADO,
            email="cancelled@example.com",
        )
        modeladmin = Mock()

        from .admin import enviar_recordatorio_compra

        with patch("eventos.admin.resend.Emails.send") as send_email, patch(
            "eventos.admin.render_to_string", return_value="<html></html>"
        ):
            enviar_recordatorio_compra(
                modeladmin, Mock(), ReservaButaca.objects.filter(evento=self.evento)
            )

        send_email.assert_called_once()
        temporal.refresh_from_db()
        confirmada.refresh_from_db()
        cancelada.refresh_from_db()
        self.assertTrue(temporal.recordatorio_compra_enviado)
        self.assertTrue(confirmada.recordatorio_compra_enviado)
        self.assertFalse(cancelada.recordatorio_compra_enviado)


class PreguntasReservaTests(TestCase):
    def setUp(self):
        self.organizador = get_user_model().objects.create_user(
            username="organizador", email="organizador@example.com", password="test"
        )
        self.evento = Evento.objects.create(
            organizador=self.organizador,
            tipo_evento="Concerto",
            nome_evento="Evento",
            descripcion_evento="Descrición",
            data_evento=timezone.now() + timedelta(days=30),
            entradas_venta=20,
            tipo_gestion_entrada=Evento.TIPO_ENTRADA_PAGINA,
            prezo_recibe_organizador=Decimal("10"),
            prezo_venta=Decimal("10"),
            pregunta1="Que talla precisas?",
            resposta1=["XL", "L", "M", "S", "XS"],
            pregunta2="Que prefires?",
            resposta2=["A", "B"],
        )
        self.client = APIClient()

    def test_evento_serializer_multipart_and_invalid_options(self):
        data = QueryDict(mutable=True)
        data.update({
            "pregunta1": "Que talla precisas?",
            "resposta1": json.dumps(["XL", "L", "M", "S", "XS"]),
        })
        serializer = EventoSerializer(self.evento, data=data, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["resposta1"], ["XL", "L", "M", "S", "XS"])

        for invalid in (["XL", "XL"], ["XL", ""], "XL"):
            serializer = EventoSerializer(self.evento, data={"resposta1": invalid}, partial=True)
            self.assertFalse(serializer.is_valid())

        serializer = EventoSerializer(self.evento, data={"pregunta1": ""}, partial=True)
        self.assertFalse(serializer.is_valid())

    def test_evento_serializer_allows_question_without_options(self):
        data = QueryDict(mutable=True)
        data.update({"pregunta1": "Que precisas?", "resposta1": "[]"})
        serializer = EventoSerializer(self.evento, data=data, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["resposta1"], [])

    def test_edit_questions_with_and_without_image_preserves_previous_answers(self):
        anterior = ReservaButaca.objects.create(
            evento=self.evento, zona="sen-plano", estado=ReservaButaca.ESTADO_CONFIRMADO,
            pregunta1="Que talla precisas?", resposta1=["XL"],
        )
        self.client.force_authenticate(self.organizador)
        url = reverse("evento_detail", args=[self.evento.id])
        datos = {"pregunta1": "Novo texto?", "resposta1": [],
                 "pregunta2": "Nova elección?", "resposta2": ["Un", "Dous"]}
        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            for formato in ("json", "multipart"):
                with self.subTest(formato=formato):
                    payload = dict(datos)
                    if formato == "multipart":
                        image = BytesIO()
                        Image.new("RGB", (1, 1)).save(image, format="PNG")
                        payload["imaxe_evento"] = SimpleUploadedFile("cartel.png", image.getvalue(), content_type="image/png")
                        payload["resposta1"] = json.dumps(datos["resposta1"])
                        payload["resposta2"] = json.dumps(datos["resposta2"])
                    response = self.client.patch(url, payload, format=formato)
                    self.assertEqual(response.status_code, 200, response.data)
                    self.assertEqual(response.data["pregunta1"], "Novo texto?")
                    self.assertEqual(response.data["resposta1"], [])
                    self.assertEqual(response.data["resposta2"], ["Un", "Dous"])

            anterior.refresh_from_db()
            self.assertEqual(anterior.pregunta1, "Que talla precisas?")
            self.assertEqual(anterior.resposta1, ["XL"])
            self.client.force_authenticate(None)
            response = self.client.get(reverse("evento_detail_public", args=[self.evento.id]))
            self.assertEqual(response.data["pregunta2"], "Nova elección?")
            response = self.client.put(
                reverse("invitacions_sen_plano", args=[self.evento.id]),
                {"cantidade": 1, "resposta1": ["Texto libre"], "resposta2": ["Dous"]},
                format="json",
            )
            self.assertEqual(response.status_code, 200, response.data)
            nova = ReservaButaca.objects.exclude(id=anterior.id).get()
            self.assertEqual(nova.pregunta1, "Novo texto?")
            self.assertEqual(nova.resposta2, ["Dous"])

    def test_free_response_is_saved_for_both_reservation_flows(self):
        self.evento.resposta1 = []
        self.evento.save()
        for name, payload in (
            ("invitacions_sen_plano", {"cantidade": 2}),
            ("reservar_entradas", {"zona": "central", "entradas": [{"row": 1, "seat": 1}, {"row": 1, "seat": 2}]}),
        ):
            payload.update({"resposta1": ["  Unha resposta libre  "], "resposta2": ["A", "B"]})
            response = self.client.generic(
                "PUT" if name == "invitacions_sen_plano" else "POST",
                reverse(name, args=[self.evento.id]),
                json.dumps(payload), content_type="application/json",
            )
            self.assertEqual(response.status_code, 200, response.data)

        reservas = ReservaButaca.objects.filter(evento=self.evento)
        self.assertEqual(reservas.count(), 4)
        for reserva in reservas:
            self.assertEqual(reserva.pregunta1, self.evento.pregunta1)
            self.assertEqual(reserva.resposta1, ["Unha resposta libre"])
        self.assertEqual(
            list(reservas.order_by("id").values_list("resposta2", flat=True)),
            [["A"], ["B"], ["A"], ["B"]],
        )

    def test_free_response_requires_one_nonblank_text(self):
        self.evento.resposta1 = []
        self.evento.save()
        url = reverse("invitacions_sen_plano", args=[self.evento.id])
        for resposta in ([], ["  "], ["a", "b"], "text"):
            response = self.client.put(
                url, {"cantidade": 1, "resposta1": resposta, "resposta2": ["A"]}, format="json"
            )
            self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(ReservaButaca.objects.exists())

    def test_public_sen_plano_saves_free_response_per_ticket(self):
        self.evento.resposta1 = []
        self.evento.save()
        response = self.client.put(
            reverse("invitacions_sen_plano", args=[self.evento.id]),
            {"cantidade": 3, "resposta1": [" Unha ", "Dúas", "Tres"], "resposta2": ["A", "B", "A"]},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        reservas = list(ReservaButaca.objects.filter(evento=self.evento).order_by("id"))
        self.assertEqual([r.resposta1 for r in reservas], [["Unha"], ["Dúas"], ["Tres"]])
        self.assertEqual([r.resposta2 for r in reservas], [["A"], ["B"], ["A"]])

    def test_public_sen_plano_rejects_incomplete_individual_free_responses(self):
        self.evento.resposta1 = []
        self.evento.save()
        url = reverse("invitacions_sen_plano", args=[self.evento.id])
        for respostas in (["Unha", " ", "Tres"], ["Unha", "Dúas"], ["Unha", "Dúas", "Tres", "Catro"]):
            response = self.client.put(
                url, {"cantidade": 3, "resposta1": respostas, "resposta2": ["A", "A", "A"]},
                format="json",
            )
            self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(ReservaButaca.objects.filter(evento=self.evento).exists())

    def test_sen_plano_saves_one_choice_per_ticket_and_lists_them(self):
        response = self.client.put(
            reverse("invitacions_sen_plano", args=[self.evento.id]),
            {"cantidade": 5, "email": "buyer@example.com", "nome_xeral": "Comprador",
             "resposta1": ["XL", "S", "S", "M", "XS"], "resposta2": ["B", "B", "A", "A", "B"]},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        reservas = list(ReservaButaca.objects.filter(evento=self.evento).order_by("id"))
        self.assertEqual(len(reservas), 5)
        for reserva, resposta, resposta2 in zip(reservas, ("XL", "S", "S", "M", "XS"), ("B", "B", "A", "A", "B")):
            self.assertEqual(reserva.pregunta1, "Que talla precisas?")
            self.assertEqual(reserva.resposta1, [resposta])
            self.assertEqual(reserva.resposta2, [resposta2])
            self.assertEqual(reserva.estado, ReservaButaca.ESTADO_TEMPORAL)

        self.client.force_authenticate(self.organizador)
        response = self.client.get(reverse("listado_invitacions", args=[self.evento.id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["invitacions"][0]["resposta1"], ["XL"])

    def test_organizer_saves_individual_invitation_emails(self):
        self.client.force_authenticate(self.organizador)
        with patch("eventos.views.xerar_pdf_entrada", return_value=BytesIO()), patch(
            "eventos.views.enviar_entrada_email"
        ) as enviar_email:
            response = self.client.put(
                reverse("invitacions_sen_plano", args=[self.evento.id]),
                {
                    "cantidade": 2,
                    "nomes": ["Ane", "Brais"],
                    "emails": ["ane@example.com", "brais@example.com"],
                },
                format="json",
            )
        self.assertEqual(response.status_code, 200, response.data)
        reservas = list(ReservaButaca.objects.filter(evento=self.evento).order_by("id"))
        self.assertEqual([reserva.nome_titular for reserva in reservas], ["Ane", "Brais"])
        self.assertEqual([reserva.numero_entrada for reserva in reservas], [1, 2])
        self.assertEqual([reserva.email for reserva in reservas], ["ane@example.com", "brais@example.com"])
        self.assertEqual(
            [chamada.args[0] for chamada in enviar_email.call_args_list],
            ["ane@example.com", "brais@example.com"],
        )
        response = self.client.get(reverse("listado_invitacions", args=[self.evento.id]))
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(
            [invitacion["email"] for invitacion in response.data["invitacions"]],
            ["ane@example.com", "brais@example.com"],
        )

    def test_organizer_invitation_answers_are_individual_and_optional(self):
        self.evento.resposta1 = []
        self.evento.save()
        self.client.force_authenticate(self.organizador)
        response = self.client.put(
            reverse("invitacions_sen_plano", args=[self.evento.id]),
            {"cantidade": 3, "resposta1": [" Primeira ", "", "Terceira"],
             "resposta2": ["A", "B", ""]},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        reservas = list(ReservaButaca.objects.filter(evento=self.evento).order_by("id"))
        self.assertEqual([r.resposta1 for r in reservas], [["Primeira"], [], ["Terceira"]])
        self.assertEqual([r.resposta2 for r in reservas], [["A"], ["B"], []])
        self.assertEqual([r.pregunta1 for r in reservas], [self.evento.pregunta1, "", self.evento.pregunta1])

    def test_organizer_invitation_rejects_invalid_answer_arrays(self):
        self.evento.resposta1 = []
        self.evento.save()
        self.client.force_authenticate(self.organizador)
        url = reverse("invitacions_sen_plano", args=[self.evento.id])
        for respostas in (
            {"resposta1": ["Un", "Dous", "Tres"], "resposta2": ["A", "B"]},
            {"resposta1": ["Un", "Dous"], "resposta2": ["A", "outra"]},
            {"resposta1": ["Un", 2], "resposta2": ["A", "B"]},
        ):
            response = self.client.put(url, {"cantidade": 2, **respostas}, format="json")
            self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(ReservaButaca.objects.filter(evento=self.evento).exists())

    def test_organizer_invitation_without_email_uses_organizer_email(self):
        self.client.force_authenticate(self.organizador)
        with patch("eventos.views.enviar_entrada_email") as enviar_email:
            response = self.client.put(
                reverse("invitacions_sen_plano", args=[self.evento.id]),
                {"cantidade": 1, "nomes": [""], "emails": [""]},
                format="json",
            )
        self.assertEqual(response.status_code, 200, response.data)
        reserva = ReservaButaca.objects.get(evento=self.evento)
        nome_organizador = self.organizador.nome_organizador or self.organizador.username
        self.assertEqual(reserva.nome_titular, nome_organizador)
        self.assertEqual(reserva.email, self.organizador.email)
        enviar_email.assert_not_called()

    def test_failed_invitation_email_is_reported_without_discarding_reservation(self):
        self.client.force_authenticate(self.organizador)
        with patch("eventos.views.xerar_pdf_entrada", return_value=BytesIO()), patch(
            "eventos.views.enviar_entrada_email", side_effect=RuntimeError("Email indispoñible")
        ):
            response = self.client.put(
                reverse("invitacions_sen_plano", args=[self.evento.id]),
                {"cantidade": 1, "nomes": ["Ane"], "emails": ["ane@example.com"]},
                format="json",
            )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["emails_fallidos"], ["ane@example.com"])
        self.assertTrue(ReservaButaca.objects.filter(evento=self.evento, email="ane@example.com").exists())

    def test_con_plano_stores_answers_and_keeps_them_on_confirmation(self):
        payload = {
            "zona": "central", "entradas": [{"row": 1, "seat": 1}, {"row": 1, "seat": 2}],
            "email": "buyer@example.com", "resposta1": ["M", "XS"], "resposta2": ["A", "A"],
        }
        url = reverse("reservar_entradas", args=[self.evento.id])
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        reservas = list(ReservaButaca.objects.filter(evento=self.evento).order_by("id"))
        self.assertEqual([reserva.resposta1 for reserva in reservas], [["M"], ["XS"]])
        response = self.client.post(url, {**payload, "confirmada": True}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        for idx, reserva in enumerate(reservas):
            reserva.refresh_from_db()
            self.assertEqual(reserva.estado, ReservaButaca.ESTADO_CONFIRMADO)
            self.assertEqual(reserva.numero_entrada, idx + 1)
            self.assertEqual(reserva.resposta1, [["M"], ["XS"]][idx])

    def test_confirmation_keeps_original_answers_if_event_questions_change(self):
        url = reverse("reservar_entradas", args=[self.evento.id])
        payload = {
            "zona": "central", "entradas": [{"row": 1, "seat": 1}],
            "resposta1": ["M"], "resposta2": ["A"],
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.evento.pregunta1 = "Outra pregunta"
        self.evento.resposta1 = ["Outra opción"]
        self.evento.save()
        response = self.client.post(url, {**payload, "confirmada": True}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        reserva = ReservaButaca.objects.get(evento=self.evento)
        self.assertEqual(reserva.pregunta1, "Que talla precisas?")
        self.assertEqual(reserva.resposta1, ["M"])

    def test_public_reservation_rejects_missing_or_invalid_answers(self):
        for answers in (
            {},
            {"resposta1": ["XL"], "resposta2": []},
            {"resposta1": ["outra"], "resposta2": ["A"]},
            {"resposta1": ["XL", "XL"], "resposta2": ["A"]},
            {"resposta1": ["XL", "S"], "resposta2": ["A"]},
            {"resposta1": "XL", "resposta2": ["A"]},
        ):
            for name, payload in (
                ("invitacions_sen_plano", {"cantidade": 1}),
                ("reservar_entradas", {"zona": "central", "entradas": [{"row": 1, "seat": 1}]}),
            ):
                response = self.client.generic(
                    "PUT" if name == "invitacions_sen_plano" else "POST",
                    reverse(name, args=[self.evento.id]),
                    json.dumps({**payload, **answers}), content_type="application/json",
                )
                self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(ReservaButaca.objects.exists())

    def test_multiple_tickets_require_one_answer_per_closed_question(self):
        for name, payload in (
            ("invitacions_sen_plano", {"cantidade": 2}),
            ("reservar_entradas", {"zona": "central", "entradas": [{"row": 1, "seat": 1}, {"row": 1, "seat": 2}]}),
        ):
            for answer in (["XL"], ["XL", ""], ["XL", "S", "M"]):
                response = self.client.generic(
                    "PUT" if name == "invitacions_sen_plano" else "POST",
                    reverse(name, args=[self.evento.id]),
                    json.dumps({**payload, "resposta1": answer, "resposta2": ["A", "A"]}),
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(ReservaButaca.objects.exists())

    def test_events_without_questions_and_organizer_invitations_remain_supported(self):
        self.evento.pregunta1 = ""
        self.evento.resposta1 = []
        self.evento.pregunta2 = ""
        self.evento.resposta2 = []
        self.evento.save()
        url = reverse("invitacions_sen_plano", args=[self.evento.id])
        response = self.client.put(url, {"cantidade": 1}, format="json")
        self.assertEqual(response.status_code, 200, response.data)

        self.evento.pregunta1 = "Pregunta"
        self.evento.resposta1 = ["Si"]
        self.evento.save()
        self.client.force_authenticate(self.organizador)
        response = self.client.put(url, {"cantidade": 1}, format="json")
        self.assertEqual(response.status_code, 200, response.data)


class PdfListadoRespostasTests(TestCase):
    def setUp(self):
        self.organizador = get_user_model().objects.create_user(
            username="pdf-org", email="pdf-org@example.com", password="test"
        )
        self.evento = Evento.objects.create(
            organizador=self.organizador,
            tipo_evento="Concerto",
            nome_evento="Evento",
            descripcion_evento="Descrición",
            data_evento=timezone.now() + timedelta(days=30),
            entradas_venta=10,
        )
        self.client = APIClient()
        self.url = reverse("descargar_pdf_listado", args=[self.evento.id])

    def test_listado_requires_event_organizer(self):
        self.assertIn(self.client.get(self.url).status_code, (401, 403))
        other = get_user_model().objects.create_user(
            username="other", email="other@example.com", password="test"
        )
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.client.force_authenticate(self.organizador)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_invitation_holders_appear_in_listing_and_downloaded_pdfs(self):
        self.client.force_authenticate(self.organizador)
        with patch("eventos.views.enviar_entrada_email"):
            response = self.client.put(
                reverse("invitacions_sen_plano", args=[self.evento.id]),
                {
                    "cantidade": 2,
                    "nomes": ["Ane", "Brais"],
                    "emails": ["ane@example.com", "brais@example.com"],
                },
                format="json",
            )
        self.assertEqual(response.status_code, 200, response.data)
        ids = [reserva["id"] for reserva in response.data["reservas"]]

        response = self.client.get(reverse("listado_invitacions", args=[self.evento.id]))
        self.assertEqual(
            [(r["nome_titular"], r["email"]) for r in response.data["invitacions"]],
            [("Ane", "ane@example.com"), ("Brais", "brais@example.com")],
        )

        for zona in ("sen-plano", "central"):
            with self.subTest(zona=zona):
                ReservaButaca.objects.filter(id__in=ids).update(zona=zona)
                response = self.client.get(self.url)
                self.assertEqual(response.status_code, 200)
                texto = "".join(
                    (page.extract_text() or "") for page in PdfReader(BytesIO(response.content)).pages
                )
                texto = "".join(texto.split())
                for value in ("Ane", "ane@example.com", "Brais", "brais@example.com"):
                    self.assertIn(value, texto)

        response = self.client.get(
            reverse("pdf_entradas_multipaxina"), {"reservas": ",".join(map(str, ids))}
        )
        self.assertEqual(response.status_code, 200)
        pages = PdfReader(BytesIO(response.content)).pages
        self.assertEqual(len(pages), 4)
        for page, nome, email in zip(
            (pages[0], pages[2]), ("Ane", "Brais"), ("ane@example.com", "brais@example.com")
        ):
            texto = page.extract_text()
            self.assertIn(nome, texto)
            self.assertIn(email, texto)

    def test_invitation_without_holder_uses_organizer_in_pdf_listing(self):
        ReservaButaca.objects.create(
            evento=self.evento, zona="sen-plano",
            tipo_reserva=ReservaButaca.TIPO_RESERVA_INVITACION,
            estado=ReservaButaca.ESTADO_CONFIRMADO,
        )
        self.client.force_authenticate(self.organizador)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        texto = "".join(PdfReader(BytesIO(response.content)).pages[0].extract_text().split())
        self.assertIn(self.organizador.email, texto)
        self.assertIn(self.organizador.username, texto)

    def test_pdf_displays_both_answers_for_each_layout(self):
        self.client.force_authenticate(self.organizador)
        for zona in ("sen-plano", "central"):
            with self.subTest(zona=zona):
                ReservaButaca.objects.create(
                    evento=self.evento, zona=zona, fila=1 if zona == "central" else None,
                    butaca=1 if zona == "central" else None,
                    tipo_reserva=ReservaButaca.TIPO_RESERVA_VENTA,
                    estado=ReservaButaca.ESTADO_CONFIRMADO, nome_titular="Asistente",
                    pregunta1="Talla?", resposta1=["XL", "S"],
                    pregunta2="Nota?", resposta2=["Texto <libre> & especial"],
                )
                response = self.client.get(self.url)
                self.assertEqual(response.status_code, 200)
                reader = PdfReader(BytesIO(response.content))
                text = "\n".join(page.extract_text() for page in reader.pages)
                for value in ("Respostas", "Talla?", "XL, S", "Nota?", "Texto <libre> & especial"):
                    self.assertIn(value, text)
                self.assertGreater(float(reader.pages[0].mediabox.width), float(reader.pages[0].mediabox.height))
                ReservaButaca.objects.all().delete()

    def test_long_response_spans_pages_without_losing_text(self):
        ReservaButaca.objects.create(
            evento=self.evento, zona="sen-plano", tipo_reserva=ReservaButaca.TIPO_RESERVA_VENTA,
            estado=ReservaButaca.ESTADO_CONFIRMADO, pregunta1="Nota?",
            resposta1=["Inicio " + "texto " * 1200 + "finalunico"],
        )
        self.client.force_authenticate(self.organizador)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        reader = PdfReader(BytesIO(response.content))
        text = "\n".join(page.extract_text() for page in reader.pages)
        self.assertGreater(len(reader.pages), 1)
        self.assertIn("Inicio", text)
        self.assertIn("finalunico", text)

    def test_old_events_keep_portrait_layout_without_answer_column(self):
        ReservaButaca.objects.create(
            evento=self.evento, zona="sen-plano", tipo_reserva=ReservaButaca.TIPO_RESERVA_VENTA,
            estado=ReservaButaca.ESTADO_CONFIRMADO,
        )
        self.client.force_authenticate(self.organizador)
        response = self.client.get(self.url)
        reader = PdfReader(BytesIO(response.content))
        self.assertNotIn("Respostas", reader.pages[0].extract_text())
        self.assertLess(float(reader.pages[0].mediabox.width), float(reader.pages[0].mediabox.height))

    def test_pdf_includes_purchase_date_and_time(self):
        reserva = ReservaButaca.objects.create(
            evento=self.evento, zona="sen-plano", tipo_reserva=ReservaButaca.TIPO_RESERVA_VENTA,
            estado=ReservaButaca.ESTADO_CONFIRMADO, nome_titular="Asistente",
        )
        reserva.data_creacion = timezone.make_aware(datetime(2026, 11, 28, 18, 30))
        reserva.save(update_fields=["data_creacion"])

        self.client.force_authenticate(self.organizador)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        reader = PdfReader(BytesIO(response.content))
        text = "\n".join(page.extract_text() for page in reader.pages)

        self.assertIn("Data de compra", " ".join(text.split()))
        self.assertIn("28 Nov 2026, 18:30", text)


class ReservaPublicaPagamentoManualTests(TestCase):
    def setUp(self):
        self.organizador = get_user_model().objects.create_user(
            username="manual-org", email="manual-org@example.com", password="test"
        )
        self.evento = Evento.objects.create(
            organizador=self.organizador, tipo_evento="Concerto", nome_evento="Evento",
            descripcion_evento="Descrición", data_evento=timezone.now() + timedelta(days=30),
            localizacion="Teatro", entradas_venta=10,
            prezo_recibe_organizador=Decimal("10.00"), prezo_venta=Decimal("10.00"),
            tipo_gestion_entrada=Evento.TIPO_ENTRADA_MANUAL,
        )
        self.client = APIClient()

    def test_public_reservation_by_organizer_is_sale_with_unpaid_ticket_and_email(self):
        self.client.force_authenticate(self.organizador)
        for endpoint, method, payload in (
            ("invitacions_sen_plano", "put", {"cantidade": 1, "nome_xeral": "Compradora"}),
            ("reservar_entradas", "post", {"zona": "central", "entradas": [{"row": 1, "seat": 1}]}),
        ):
            with self.subTest(endpoint=endpoint):
                response = getattr(self.client, method)(
                    reverse(endpoint, args=[self.evento.id]),
                    {**payload, "orixe_reserva": "publica", "email": "buyer@example.com"},
                    format="json",
                )
                self.assertEqual(response.status_code, 200, response.data)
                reserva = ReservaButaca.objects.get(id=response.data["reservas"][0]["id"])
                self.assertEqual(reserva.tipo_reserva, ReservaButaca.TIPO_RESERVA_VENTA)
                self.assertEqual(reserva.email, "buyer@example.com")
                with patch("eventos.email_entradas.resend.Emails.send") as send:
                    response = self.client.post(
                        reverse("enviar_entradas", args=[self.evento.id]),
                        {"entradas": [{"id": reserva.id}], "email": reserva.email},
                        format="json",
                    )
                self.assertEqual(response.status_code, 200, response.data)
                message = send.call_args.args[0]
                self.assertIn("As túas Entradas", message["html"])
                self.assertNotIn("<h1>Invitacións</h1>", message["html"])
                pdf = BytesIO(base64.b64decode(message["attachments"][0]["content"]))
                text = PdfReader(pdf).pages[0].extract_text()
                self.assertIn("Non pagada", text)
                self.assertNotIn("Invitación", text)

    def test_public_reservation_by_organizer_requires_online_payment(self):
        self.evento.tipo_gestion_entrada = Evento.TIPO_ENTRADA_PAGINA
        self.evento.save()
        self.client.force_authenticate(self.organizador)
        for endpoint, method, payload in (
            ("invitacions_sen_plano", "put", {"cantidade": 1}),
            ("reservar_entradas", "post", {"zona": "central", "entradas": [{"row": 1, "seat": 1}]}),
        ):
            with self.subTest(endpoint=endpoint):
                response = getattr(self.client, method)(
                    reverse(endpoint, args=[self.evento.id]),
                    {**payload, "orixe_reserva": "publica", "email": "buyer@example.com"},
                    format="json",
                )
                self.assertEqual(response.status_code, 200, response.data)
                reserva = ReservaButaca.objects.get(id=response.data["reservas"][0]["id"])
                self.assertEqual(reserva.tipo_reserva, ReservaButaca.TIPO_RESERVA_VENTA)
                self.assertEqual(reserva.estado, ReservaButaca.ESTADO_TEMPORAL)

    def test_only_event_organizer_can_create_invitations(self):
        for authenticated, tipo in ((False, ReservaButaca.TIPO_RESERVA_VENTA), (True, ReservaButaca.TIPO_RESERVA_INVITACION)):
            self.client.force_authenticate(self.organizador if authenticated else None)
            for endpoint, method, payload in (
                ("invitacions_sen_plano", "put", {"cantidade": 1}),
                ("reservar_entradas", "post", {"zona": "central", "entradas": [{"row": 1, "seat": 1 if authenticated else 2}]}),
            ):
                with self.subTest(authenticated=authenticated, endpoint=endpoint):
                    response = getattr(self.client, method)(
                        reverse(endpoint, args=[self.evento.id]),
                        {**payload, "orixe_reserva": "organizador"},
                        format="json",
                    )
                    self.assertEqual(response.status_code, 200, response.data)
                    reserva = ReservaButaca.objects.get(id=response.data["reservas"][0]["id"])
                    self.assertEqual(reserva.tipo_reserva, tipo)

    def test_online_and_free_ticket_watermarks_remain_unchanged(self):
        reserva = ReservaButaca.objects.create(
            evento=self.evento, tipo_reserva=ReservaButaca.TIPO_RESERVA_VENTA,
            estado=ReservaButaca.ESTADO_CONFIRMADO, nome_titular="Compradora",
            email="buyer@example.com", zona="sen-plano",
        )
        for tipo, marca in ((Evento.TIPO_ENTRADA_PAGINA, "Pagado"), (Evento.TIPO_ENTRADA_GRATIS, "De Balde")):
            with self.subTest(tipo=tipo):
                self.evento.tipo_gestion_entrada = tipo
                texto = PdfReader(xerar_pdf_entrada(reserva, self.evento)).pages[0].extract_text()
                self.assertIn(marca, texto)
                self.assertNotIn("Non pagada", texto)


class PdfEntradaInvitacionTests(TestCase):
    def test_invitation_pdf_shows_zero_cost_without_fees_or_payment_details(self):
        organizador = get_user_model().objects.create_user(
            username="pdf-invite-org", email="pdf-invite-org@example.com", password="test"
        )
        evento = Evento.objects.create(
            organizador=organizador,
            tipo_evento="Concerto",
            nome_evento="Evento",
            descripcion_evento="Descrición",
            data_evento=timezone.now() + timedelta(days=30),
            localizacion="Teatro",
            entradas_venta=10,
            prezo_recibe_organizador=Decimal("10.00"),
            prezo_venta=Decimal("12.50"),
            gastos_xestion=Decimal("5.00"),
            tipo_gestion_entrada=Evento.TIPO_ENTRADA_PAGINA,
            procedimiento_cobro_manual="Non debe aparecer",
        )
        reserva = ReservaButaca.objects.create(
            evento=evento,
            zona="sen-plano",
            tipo_reserva=ReservaButaca.TIPO_RESERVA_INVITACION,
            estado=ReservaButaca.ESTADO_CONFIRMADO,
            nome_titular="Invitada",
            email="invitada@example.com",
            codigo_validacion="INVITACION-1",
        )

        pdf = xerar_pdf_entrada(reserva, evento)
        texto = "\n".join(paxina.extract_text() or "" for paxina in PdfReader(pdf).pages)

        self.assertIn("0 €", texto)
        self.assertIn("Invitación", texto)
        self.assertNotIn("12.50", texto)
        self.assertNotIn("xestión", texto.lower())
        self.assertNotIn("Non debe aparecer", texto)


class NumerosEntradaTests(TestCase):
    def setUp(self):
        self.organizador = get_user_model().objects.create_user(
            username="numeros-org", email="numeros@example.com", password="test"
        )
        self.evento = Evento.objects.create(
            organizador=self.organizador, tipo_evento="Concerto", nome_evento="Evento",
            descripcion_evento="Descrición", data_evento=timezone.now() + timedelta(days=30),
            localizacion="Teatro", entradas_venta=10,
        )
        self.client = APIClient()

    def crear_reserva(self, **kwargs):
        return ReservaButaca.objects.create(
            evento=self.evento, zona="sen-plano", nome_titular="Asistente",
            email="asistente@example.com", **kwargs,
        )

    def test_numbers_are_assigned_on_confirmation_and_never_reused(self):
        temporal = self.crear_reserva(estado=ReservaButaca.ESTADO_TEMPORAL)
        copia_temporal = ReservaButaca.objects.get(pk=temporal.pk)
        primeira = self.crear_reserva(estado=ReservaButaca.ESTADO_CONFIRMADO)
        self.assertIsNone(temporal.numero_entrada)
        self.assertEqual(primeira.numero_entrada, 1)

        temporal.estado = ReservaButaca.ESTADO_CONFIRMADO
        temporal.save(update_fields=["estado"])
        self.assertEqual(temporal.numero_entrada, 2)
        temporal.refresh_from_db()
        temporal.save()
        self.assertEqual(temporal.numero_entrada, 2)
        copia_temporal.estado = ReservaButaca.ESTADO_CONFIRMADO
        copia_temporal.save(update_fields=["estado"])
        self.assertEqual(copia_temporal.numero_entrada, 2)

        primeira.delete()
        seguinte = self.crear_reserva(estado=ReservaButaca.ESTADO_CONFIRMADO)
        self.assertEqual(seguinte.numero_entrada, 3)

        outro_evento = Evento.objects.create(
            organizador=self.organizador, tipo_evento="Concerto", nome_evento="Outro",
            descripcion_evento="Descrición", data_evento=timezone.now() + timedelta(days=30),
        )
        outra = ReservaButaca.objects.create(
            evento=outro_evento, zona="sen-plano", estado=ReservaButaca.ESTADO_CONFIRMADO
        )
        self.assertEqual(outra.numero_entrada, 1)

    def test_existing_confirmed_tickets_are_numbered_in_original_list_order(self):
        dezaoito = self.crear_reserva(estado=ReservaButaca.ESTADO_CONFIRMADO, codigo_validacion="18-ABC")
        dous = self.crear_reserva(estado=ReservaButaca.ESTADO_CONFIRMADO, codigo_validacion="2-ABC")
        temporal = self.crear_reserva(estado=ReservaButaca.ESTADO_TEMPORAL)
        ReservaButaca.objects.filter(evento=self.evento).update(numero_entrada=None)
        self.evento.contador_entradas.delete()

        migration = import_module("eventos.migrations.0058_contadorentradasevento_reservabutaca_numero_entrada_and_more")
        migration.numerar_entradas_existentes(apps, SimpleNamespace(connection=connection))
        dezaoito.refresh_from_db()
        dous.refresh_from_db()
        temporal.refresh_from_db()
        self.assertEqual((dezaoito.numero_entrada, dous.numero_entrada), (1, 2))
        self.assertIsNone(temporal.numero_entrada)
        nova = self.crear_reserva(estado=ReservaButaca.ESTADO_CONFIRMADO)
        self.assertEqual(nova.numero_entrada, 3)

    def test_ticket_and_organizer_listing_use_same_persistent_number(self):
        primeira = self.crear_reserva(estado=ReservaButaca.ESTADO_CONFIRMADO, codigo_validacion="Z-CODE")
        segunda = self.crear_reserva(estado=ReservaButaca.ESTADO_CONFIRMADO, codigo_validacion="A-CODE")
        primeira.delete()
        self.client.force_authenticate(self.organizador)

        response = self.client.get(reverse("listado_invitacions", args=[self.evento.id]))
        self.assertEqual(response.data["invitacions"][0]["numero_entrada"], 2)
        response = self.client.get(reverse("descargar_pdf_listado", args=[self.evento.id]))
        texto = " ".join(PdfReader(BytesIO(response.content)).pages[0].extract_text().split())
        self.assertIn("2 Asistente", texto)
        pdf = xerar_pdf_entrada(segunda, self.evento)
        self.assertIn("Entrada Nº 2", PdfReader(pdf).pages[0].extract_text())

    def test_ticket_number_appears_in_single_multi_and_recovery_emails(self):
        from .email_entradas import (
            enviar_entrada_email, enviar_entrada_email_multi, enviar_entradas_recuperadas_email,
        )

        reserva = self.crear_reserva(
            estado=ReservaButaca.ESTADO_CONFIRMADO,
            tipo_reserva=ReservaButaca.TIPO_RESERVA_VENTA,
            codigo_validacion="CODIGO",
        )
        outra = self.crear_reserva(
            estado=ReservaButaca.ESTADO_CONFIRMADO,
            tipo_reserva=ReservaButaca.TIPO_RESERVA_VENTA,
            codigo_validacion="OUTRO",
        )
        with patch("eventos.email_entradas.resend.Emails.send") as send:
            enviar_entrada_email("asistente@example.com", BytesIO(b"pdf"), self.evento, reserva)
            self.assertIn("Número de entrada: 1", send.call_args.args[0]["html"])
            enviar_entrada_email_multi(
                "asistente@example.com", [(BytesIO(b"pdf"), reserva), (BytesIO(b"pdf"), outra)],
                self.evento, [reserva, outra],
            )
            self.assertIn("Número de entrada: 1", send.call_args.args[0]["html"])
            self.assertIn("Número de entrada: 2", send.call_args.args[0]["html"])
            enviar_entradas_recuperadas_email(
                "asistente@example.com",
                {self.evento.id: {"evento": self.evento, "reservas": [reserva]}},
                [(BytesIO(b"pdf"), self.evento.id, reserva.id)],
            )
            self.assertIn("Número de entrada: 1", send.call_args.args[0]["html"])
            reserva.tipo_reserva = ReservaButaca.TIPO_RESERVA_INVITACION
            enviar_entrada_email("asistente@example.com", BytesIO(b"pdf"), self.evento, reserva)
            self.assertIn("Número de entrada: 1", send.call_args.args[0]["html"])


class PdfFacturaTests(TestCase):
    def test_paid_watermark_matches_invitation_style(self):
        evento = SimpleNamespace(nome_evento="Evento")
        organizador = SimpleNamespace(nome="Organizador", apelidos="Apelidos", nif="123", enderezo="Enderezo")
        pdf = xerar_pdf_factura(evento, organizador, 10.0, 12.1, "FAC-1")
        reader = PdfReader(pdf)
        self.assertEqual(len(reader.pages), 1)
        page = reader.pages[0]
        self.assertIn("Pagada", page.extract_text())
        self.assertIn("FAC-1", page.extract_text())
        self.assertIn("12.10", page.extract_text())

        operations = ContentStream(page.get_contents(), reader).operations
        text_index = next(
            i for i, (args, op) in enumerate(operations)
            if op == b"Tj" and str(args[0]) == "Pagada"
        )
        start = next(i for i in range(text_index, -1, -1) if operations[i][1] == b"q")
        watermark = operations[start:text_index]
        font = next(args for args, op in watermark if op == b"Tf")
        self.assertEqual(font[1], 48)
        self.assertEqual(page["/Resources"]["/Font"][font[0]]["/BaseFont"], "/Helvetica-Bold")
        fill = next(args for args, op in watermark if op == b"rg")
        for actual, expected in zip(fill, (0.1, 0.35, 0.65)):
            self.assertAlmostEqual(float(actual), expected)
        matrix = next(args for args, op in watermark if op == b"cm")
        for actual, expected in zip(matrix[:4], (0.707107, 0.707107, -0.707107, 0.707107)):
            self.assertAlmostEqual(float(actual), expected, places=5)
        self.assertAlmostEqual(float(matrix[4]), float(page.mediabox.width) / 2, places=3)
        self.assertAlmostEqual(float(matrix[5]), float(page.mediabox.height) / 2, places=3)
        alphas = [
            page["/Resources"]["/ExtGState"][args[0]]
            for args, op in watermark if op == b"gs"
        ]
        self.assertTrue(any(float(state.get("/ca", 1)) == 0.18 for state in alphas))


class PdfContratoPrezoTests(TestCase):
    def test_contract_uses_saved_fee_for_new_and_existing_events(self):
        organizador = get_user_model().objects.create_user(
            username="contract-org", email="contract@example.com", password="test"
        )
        for prezo_venta, gastos in (("128.32", "7,32"), ("127.05", "6,05")):
            with self.subTest(prezo_venta=prezo_venta):
                evento = Evento(
                    organizador=organizador,
                    nome_evento="Evento",
                    data_evento=timezone.now(),
                    tipo_gestion_entrada=Evento.TIPO_ENTRADA_PAGINA,
                    prezo_base=Decimal("100"),
                    ive_seleccionado=21,
                    prezo_recibe_organizador=Decimal("121"),
                    prezo_venta=Decimal(prezo_venta),
                )
                pdf, _ = xerar_pdf_contrato(evento, {"email": organizador.email})
                texto = "\n".join(page.extract_text() or "" for page in PdfReader(pdf).pages)
                self.assertIn(f"Gastos de xestión: {gastos}", texto)
