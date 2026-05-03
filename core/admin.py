from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as DefaultUserAdmin
from django.utils.html import format_html
from django.urls import path, reverse
from django.shortcuts import redirect
from .models import Item, Claim, PendingClaim

class ClaimInline(admin.TabularInline):
    model = Claim
    extra = 0
    readonly_fields = ('user', 'message', 'created_at')

class ItemInline(admin.TabularInline):
    model = Item
    fk_name = 'user'
    extra = 0
    readonly_fields = ('title', 'category', 'status', 'is_resolved', 'created_at')

class UserClaimInline(admin.TabularInline):
    model = Claim
    fk_name = 'user'
    extra = 0
    readonly_fields = ('item', 'message', 'additional_details', 'status', 'created_at')

# Unregister default user admin and register our customized one
admin.site.unregister(User)

@admin.register(User)
class UserAdmin(DefaultUserAdmin):
    inlines = [ItemInline, UserClaimInline]

@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'status', 'user', 'is_resolved', 'date')
    list_filter = ('status', 'category', 'is_resolved', 'date')
    search_fields = ('title', 'description', 'location')
    inlines = [ClaimInline]

@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
    list_display = ('item', 'user', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('user__username', 'item__title')
    actions = ['approve_claims', 'reject_claims']

    @admin.action(description='Approve selected claims')
    def approve_claims(self, request, queryset):
        queryset.update(status='Approved')
        # Resolve the associated items and set them to Resolved
        for claim in queryset:
            claim.item.is_resolved = True
            claim.item.lifecycle_status = 'Resolved'
            claim.item.claimed_by = claim.user
            claim.item.save()
            # Also reject other pending claims for this item
            Claim.objects.filter(item=claim.item, status='Pending').exclude(id=claim.id).update(status='Rejected')

    @admin.action(description='Reject selected claims')
    def reject_claims(self, request, queryset):
        queryset.update(status='Rejected')

@admin.register(PendingClaim)
class PendingClaimAdmin(admin.ModelAdmin):
    list_display = ('item', 'user', 'message', 'additional_details', 'created_at', 'claim_actions')
    search_fields = ('user__username', 'item__title')
    list_display_links = None # Prevent clicking on rows so they just use actions

    def get_queryset(self, request):
        return super().get_queryset(request).filter(status='Pending')

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('<int:claim_id>/approve/', self.admin_site.admin_view(self.process_approve), name='pendingclaim-approve'),
            path('<int:claim_id>/reject/', self.admin_site.admin_view(self.process_reject), name='pendingclaim-reject'),
        ]
        return custom_urls + urls

    def claim_actions(self, obj):
        return format_html(
            '<a class="button" style="background-color: #22c55e; color: white;" href="{}">Approve</a>&nbsp;'
            '<a class="button" style="background-color: #ef4444; color: white;" href="{}">Reject</a>',
            reverse('admin:pendingclaim-approve', args=[obj.pk]),
            reverse('admin:pendingclaim-reject', args=[obj.pk])
        )
    claim_actions.short_description = 'Actions'
    claim_actions.allow_tags = True

    def process_approve(self, request, claim_id):
        claim = Claim.objects.get(pk=claim_id)
        if claim.status == 'Pending':
            claim.status = 'Approved'
            claim.save()
            claim.item.is_resolved = True
            claim.item.lifecycle_status = 'Resolved'
            claim.item.claimed_by = claim.user
            claim.item.save()
            Claim.objects.filter(item=claim.item, status='Pending').exclude(id=claim.id).update(status='Rejected')
        return redirect('admin:core_pendingclaim_changelist')

    def process_reject(self, request, claim_id):
        claim = Claim.objects.get(pk=claim_id)
        if claim.status == 'Pending':
            claim.status = 'Rejected'
            claim.save()
        return redirect('admin:core_pendingclaim_changelist')

