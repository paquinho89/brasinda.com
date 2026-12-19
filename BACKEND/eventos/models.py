from django.db import models, router, transaction
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

User = get_user_model()
# Create your models here.
class Evento(models.Model):
    contrato_uid = models.CharField(
        max_length=32,
        unique=True,
        null=True,
        blank=True,
        help_text="Identificador único da sinatura do contrato."
    )
    total_dinheiro_recadado = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Total de diñeiro recadado polas vendas deste evento"
    )
    total_gastos_xestion = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Total absoluto de gastos de xestión deste evento"
    )
    total_gastos_xestion_iva = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Total absoluto de gastos de xestión deste evento con IVE"
    )
    total_a_pagar_ao_organizador = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Total a transferir ao organizador tras descontar gastos de xestión"
    )
    contrato_pdf = models.FileField(
        upload_to="contratos/",
        null=True,
        blank=True,
        help_text="Arquivo PDF do contrato asinado."
    )
    contrato_timestamp = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Data e hora de sinatura do contrato."
    )
    contrato_ip = models.CharField(
        max_length=45,
        null=True,
        blank=True,
        help_text="IP dende onde se asinou o contrato."
    )
    contrato_navegador = models.CharField(
        max_length=256,
        null=True,
        blank=True,
        help_text="Navegador do usuario ao asinar o contrato."
    )
    TIPO_ENTRADA_PAGINA = 'pagina'
    TIPO_ENTRADA_MANUAL = 'manual'
    TIPO_ENTRADA_GRATIS = 'gratis'
    
    TIPO_ENTRADA_CHOICES = [
        (TIPO_ENTRADA_PAGINA, 'a través da páxina'),
        (TIPO_ENTRADA_MANUAL, 'a través do organizador'),
        (TIPO_ENTRADA_GRATIS, 'de balde'),
    ]

    IVE_NINGUN = 0
    IVE_REDUCIDO = 10
    IVE_NORMAL = 21
    IVE_CHOICES = [
        (IVE_NINGUN, 'Sen IVE'),
        (IVE_REDUCIDO, 'IVE reducido (10%)'),
        (IVE_NORMAL, 'IVE normal (21%)'),
    ]
    
    organizador = models.ForeignKey(User, on_delete=models.CASCADE)
    tipo_evento = models.CharField(max_length=100)
    nome_evento = models.CharField(max_length=200)
    descripcion_evento = models.TextField()
    pregunta1 = models.TextField(blank=True, default="")
    resposta1 = models.JSONField(default=list, blank=True)
    pregunta2 = models.TextField(blank=True, default="")
    resposta2 = models.JSONField(default=list, blank=True)
    imaxe_evento = models.ImageField(upload_to='eventos/', blank=True, null=True)
    data_evento = models.DateTimeField()
    data_evento_inicio = models.DateTimeField(null=True, blank=True)
    data_evento_fin = models.DateTimeField(null=True, blank=True)
    # Só informativo: non abre nin pecha a taquilla automaticamente
    data_apertura_taquilla = models.DateTimeField(null=True, blank=True)
    # Momento a partir do cal xa non se poden mercar nin reservar entradas
    data_peche_taquilla = models.DateTimeField(null=True, blank=True)
    localizacion = models.CharField(max_length=200, blank=True, null=True)
    localidade = models.CharField(max_length=100, blank=True, null=True)
    nota_lugar = models.CharField(max_length=100, blank=True, null=True)
    coordenadas = models.JSONField(blank=True, null=True, help_text="[lat, lon] ou {lat, lon}")
    tipo_localizacion = models.CharField(max_length=200, blank=True, null=True)
    entradas_venta = models.PositiveIntegerField(default=0)
    entradas_reservadas= models.PositiveIntegerField(default=0)
    entradas_vendidas= models.PositiveIntegerField(default=0)
    prezo_areas = models.BooleanField(default=False)
    prezo_base = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    prezo_recibe_organizador = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    prezo_venta = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    ive_seleccionado = models.PositiveSmallIntegerField(choices=IVE_CHOICES, default=IVE_NINGUN)
    asume_gastos_organizador = models.BooleanField(default=False)
    tipo_gestion_entrada = models.CharField(max_length=20, choices=TIPO_ENTRADA_CHOICES, null=True, blank=True)
    procedimiento_cobro_manual = models.TextField(blank=True, null=True)
    condiciones_confirmacion = models.BooleanField(default=False)
    evento_cancelado = models.BooleanField(default=False)
    xustificacion_cancelacion = models.TextField(blank=True, null=True)
    codigo_factura = models.CharField(max_length=20, blank=True, null=True)
    factura_pdf = models.FileField(upload_to="contratos/facturas/", null=True, blank=True)
    factura_pdf = models.FileField(
        upload_to="facturas/",
        null=True,
        blank=True,
        help_text="Arquivo PDF da factura."
    )

    gastos_xestion = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        help_text="Porcentaxe de gastos de xestión aplicado ao evento (ex: 5.00 para 5%)"
    )
    data_creacion = models.DateTimeField(auto_now_add=True)
    evento_verificado = models.BooleanField(default=False)
    evento_envio_email_agradecemento_cobro = models.BooleanField(default=False)
    evento_cobrado = models.BooleanField(default=False)

    def actualizar_totais(self):
        self.total_dinheiro_recadado = Decimal(str(self.total_dinheiro_recadado or 0))
        porcentaxe = Decimal(str(self.gastos_xestion or 0))
        self.total_gastos_xestion = self.total_dinheiro_recadado * porcentaxe / Decimal('100')
        self.total_gastos_xestion_iva = self.total_gastos_xestion * Decimal('1.21')
        self.total_a_pagar_ao_organizador = self.total_dinheiro_recadado - self.total_gastos_xestion_iva

    def save(self, *args, **kwargs):
        update_fields = kwargs.get('update_fields')
        totais = {'total_gastos_xestion', 'total_gastos_xestion_iva', 'total_a_pagar_ao_organizador'}
        if update_fields is not None:
            update_fields = set(update_fields)
        if update_fields is None or update_fields & (totais | {'total_dinheiro_recadado', 'gastos_xestion'}):
            self.actualizar_totais()
            if update_fields is not None:
                update_fields |= totais
        if update_fields is not None:
            kwargs['update_fields'] = update_fields
        if self.data_evento_inicio is None and self.data_evento is not None:
            self.data_evento_inicio = self.data_evento
        if self.data_evento is None and self.data_evento_inicio is not None:
            self.data_evento = self.data_evento_inicio
        if self.data_evento_fin is None:
            self.data_evento_fin = self.data_evento_inicio

        if self.prezo_venta is not None:
            porcentaxe = self.gastos_xestion if self.gastos_xestion is not None else Decimal('5.0')
            prezo = self.prezo_venta if isinstance(self.prezo_venta, Decimal) else Decimal(str(self.prezo_venta))
            porcentaxe = porcentaxe if isinstance(porcentaxe, Decimal) else Decimal(str(porcentaxe))
            self.prezo_pvp = prezo * (Decimal('1.0') + (porcentaxe / Decimal('100.0')))
        else:
            self.prezo_pvp = None
        return super().save(*args, **kwargs)

    @property
    def taquilla_pechada(self):
        from django.utils import timezone
        return self.data_peche_taquilla is not None and timezone.now() >= self.data_peche_taquilla

    def __str__(self):
        return self.nome_evento


class ZonaPrezo(models.Model):
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name="zonas")
    nome = models.CharField(max_length=100)
    prezo_recibe_organizador = models.DecimalField(max_digits=8, decimal_places=2)
    prezo_venta = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.prezo_venta is None and self.prezo_recibe_organizador is not None and self.evento.gastos_xestion is not None:
            self.prezo_venta = self.prezo_recibe_organizador * (1 + (self.evento.gastos_xestion / 100))
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} ({self.prezo_venta} €) - {self.evento.nome_evento}"

class ContadorEntradasEvento(models.Model):
    evento = models.OneToOneField(Evento, on_delete=models.CASCADE, related_name="contador_entradas")
    ultimo_numero = models.PositiveIntegerField(default=0)


class ReservaButaca(models.Model):
    TIPO_RESERVA_INVITACION = 'invitacion'
    TIPO_RESERVA_VENTA = 'venta'

    TIPO_RESERVA_CHOICES = [
        (TIPO_RESERVA_INVITACION, 'Invitación'),
        (TIPO_RESERVA_VENTA, 'Venda'),
    ]

    ESTADO_TEMPORAL = 'temporal'
    ESTADO_CONFIRMADO = 'confirmado'
    ESTADO_CANCELADO = 'cancelado'
    
    ESTADO_CHOICES = [
        (ESTADO_TEMPORAL, 'Temporal'),
        (ESTADO_CONFIRMADO, 'Confirmado'),
        (ESTADO_CANCELADO, 'Cancelado'),
    ]
    
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name="reservas_butacas")
    numero_entrada = models.PositiveIntegerField(null=True, blank=True, editable=False)
    organizador = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reservas_butacas", null=True, blank=True)
    zona = models.CharField(max_length=20)
    fila = models.PositiveIntegerField(null=True, blank=True)
    butaca = models.PositiveIntegerField(null=True, blank=True)
    tipo_reserva = models.CharField(max_length=20, choices=TIPO_RESERVA_CHOICES, default=TIPO_RESERVA_INVITACION)
    nome_titular = models.CharField(max_length=200, null=True, blank=True)
    lugar_entrada = models.CharField(max_length=200, null=True, blank=True)
    prezo_entrada = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    prezo_pvp = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    data_creacion = models.DateTimeField(auto_now_add=True)
    email = models.EmailField(blank=True, null=True)
    pregunta1 = models.TextField(blank=True, default="")
    resposta1 = models.JSONField(default=list, blank=True)
    pregunta2 = models.TextField(blank=True, default="")
    resposta2 = models.JSONField(default=list, blank=True)
    fecha_expiracion = models.DateTimeField(blank=True, null=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default=ESTADO_TEMPORAL)
    codigo_validacion = models.CharField(max_length=20, blank=True, null=True)
    entrada_usada_validacion = models.BooleanField(default=False)
    recordatorio_compra_enviado = models.BooleanField(
        default=False,
        help_text="Indica se xa se enviou un email recordatorio para completar a compra"
    )
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["evento", "zona", "fila", "butaca"], name="unique_reserva_butaca"),
            models.UniqueConstraint(fields=["evento", "numero_entrada"], name="unique_numero_entrada_evento"),
        ]

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        if (
            self.estado != self.ESTADO_CONFIRMADO
            or self.numero_entrada is not None
            or (update_fields is not None and "estado" not in update_fields)
        ):
            return super().save(*args, **kwargs)

        using = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=using):
            Evento.objects.using(using).select_for_update().get(pk=self.evento_id)
            if self.pk:
                numero_existente = (
                    type(self).objects.using(using).select_for_update()
                    .filter(pk=self.pk).values_list("numero_entrada", flat=True).first()
                )
                if numero_existente is not None:
                    self.numero_entrada = numero_existente
            if self.numero_entrada is None:
                contador, _ = ContadorEntradasEvento.objects.using(using).get_or_create(
                    evento_id=self.evento_id
                )
                contador.ultimo_numero += 1
                contador.save(using=using, update_fields=["ultimo_numero"])
                self.numero_entrada = contador.ultimo_numero
            if update_fields is not None:
                kwargs["update_fields"] = set(update_fields) | {"numero_entrada"}
            return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.evento_id} {self.zona} fila {self.fila} butaca {self.butaca}"
    
    def esta_expirada(self):
        """Verifica si la reserva temporal ha expirado"""
        if self.estado != self.ESTADO_TEMPORAL:
            return False
        if self.fecha_expiracion is None:
            return False
        return timezone.now() > self.fecha_expiracion


class SuscripcionNewsletter(models.Model):
    """Modelo para xestionar as suscripcións á newsletter de eventos"""
    email = models.EmailField(unique=True, verbose_name="Email")
    zonas_interes = models.TextField(blank=True, null=True, verbose_name="Zonas de interese", 
                                     help_text="Lugares dos eventos nos que comprou entradas (separados por comas)")
    fecha_alta = models.DateTimeField(auto_now_add=True, verbose_name="Data de alta")
    activo = models.BooleanField(default=True, verbose_name="Activo")
    
    class Meta:
        verbose_name = "Suscripción Newsletter"
        verbose_name_plural = "Suscripcións Newsletter"
        ordering = ['-fecha_alta']
    
    def __str__(self):
        return f"{self.email} ({'Activo' if self.activo else 'Inactivo'})"
    
    def engadir_zona(self, nova_zona):
        """Engade unha nova zona á lista de zonas de interese se non existe"""
        if not self.zonas_interes:
            self.zonas_interes = nova_zona
        else:
            zonas = [z.strip() for z in self.zonas_interes.split(',')]
            if nova_zona not in zonas:
                zonas.append(nova_zona)
                self.zonas_interes = ', '.join(zonas)
        self.save()