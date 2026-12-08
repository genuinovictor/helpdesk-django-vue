from django.contrib import admin

from .models import Categoria, Chamado, HistoricoStatus, Interacao, Perfil


class InteracaoInline(admin.TabularInline):
    model = Interacao
    extra = 0


class HistoricoInline(admin.TabularInline):
    model = HistoricoStatus
    extra = 0
    readonly_fields = ["de", "para", "autor", "criado_em"]


@admin.register(Chamado)
class ChamadoAdmin(admin.ModelAdmin):
    list_display = ["id", "titulo", "categoria", "prioridade", "status", "responsavel", "criado_em", "prazo_sla"]
    list_filter = ["status", "prioridade", "categoria"]
    search_fields = ["titulo", "descricao"]
    inlines = [InteracaoInline, HistoricoInline]


admin.site.register(Categoria)
admin.site.register(Perfil)
