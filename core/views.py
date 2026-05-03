from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Item, Claim
from .forms import ItemForm
from django.db.models import Q
from django.core.paginator import Paginator
import difflib

def home(request):
    total_lost = Item.objects.filter(status='Lost', is_resolved=False).count()
    total_found = Item.objects.filter(status='Found', is_resolved=False).count()
    return render(request, 'core/home.html', {
        'total_lost': total_lost,
        'total_found': total_found,
    })

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to CampusTrace, {user.username}!")
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'core/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('dashboard')
    else:
        form = AuthenticationForm()
    return render(request, 'core/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('home')

def get_matches(item):
    """Smart matching based on weighted similarity of title, description, and location."""
    other_status = 'Found' if item.status == 'Lost' else 'Lost'
    targets = Item.objects.filter(
        status=other_status, 
        category=item.category, 
        lifecycle_status='Active'
    ).exclude(user=item.user)
    
    matches_with_scores = []
    for target in targets:
        title_sim = difflib.SequenceMatcher(None, item.title.lower(), target.title.lower()).ratio()
        desc_sim = difflib.SequenceMatcher(None, item.description.lower(), target.description.lower()).ratio()
        loc_sim = difflib.SequenceMatcher(None, item.location.lower(), target.location.lower()).ratio()
        
        score = (title_sim * 0.5) + (desc_sim * 0.3) + (loc_sim * 0.2)
        if score >= 0.5:
            matches_with_scores.append((score, target))
            
    matches_with_scores.sort(key=lambda x: x[0], reverse=True)
    return [match for score, match in matches_with_scores][:3]

@login_required
def dashboard(request):
    user_items = Item.objects.filter(user=request.user).order_by('-created_at')
    lost_count = user_items.filter(status='Lost').count()
    found_count = user_items.filter(status='Found').count()
    
    # Calculate claims on user's items
    total_claims = Claim.objects.filter(item__in=user_items).count()
    recent_claims = Claim.objects.filter(item__in=user_items, status='Pending').order_by('-created_at')[:5]
    
    # Matches
    all_matches = []
    for item in user_items.filter(lifecycle_status='Active'):
        matches = get_matches(item)
        if matches:
            for match in matches:
                all_matches.append({
                    'my_item': item,
                    'matched_item': match,
                })
            
    # Remove duplicates from matches based on matched_item
    unique_matches = []
    seen_matches = set()
    for m in all_matches:
        if m['matched_item'].id not in seen_matches:
            seen_matches.add(m['matched_item'].id)
            unique_matches.append(m)
            
    total_matches = len(unique_matches)
            
    # My submitted claims
    my_claims = Claim.objects.filter(user=request.user).order_by('-created_at')
    
    admin_pending_claims = Claim.objects.filter(status='Pending').order_by('-created_at') if request.user.is_superuser else None
            
    return render(request, 'core/dashboard.html', {
        'lost_count': lost_count,
        'found_count': found_count,
        'total_claims': total_claims,
        'total_matches': total_matches,
        'recent_items': user_items[:5],
        'matches': unique_matches[:5],
        'recent_claims': recent_claims,
        'my_claims': my_claims,
        'admin_pending_claims': admin_pending_claims,
    })

@login_required
def approve_claim_frontend(request, claim_id):
    if not request.user.is_superuser:
        messages.error(request, "Access Denied.")
        return redirect('dashboard')
    
    claim = get_object_or_404(Claim, pk=claim_id)
    if claim.status == 'Pending':
        claim.status = 'Approved'
        claim.save()
        claim.item.is_resolved = True
        claim.item.lifecycle_status = 'Resolved'
        claim.item.claimed_by = claim.user
        claim.item.save()
        Claim.objects.filter(item=claim.item, status='Pending').exclude(id=claim.id).update(status='Rejected')
        messages.success(request, f"Claim for '{claim.item.title}' approved successfully.")
    return redirect('dashboard')

@login_required
def reject_claim_frontend(request, claim_id):
    if not request.user.is_superuser:
        messages.error(request, "Access Denied.")
        return redirect('dashboard')
        
    claim = get_object_or_404(Claim, pk=claim_id)
    if claim.status == 'Pending':
        claim.status = 'Rejected'
        claim.save()
        messages.success(request, f"Claim for '{claim.item.title}' has been rejected.")
    return redirect('dashboard')

@login_required
def delete_item_frontend(request, pk):
    if not request.user.is_superuser:
        messages.error(request, "Access Denied.")
        return redirect('item_list')
        
    item = get_object_or_404(Item, pk=pk)
    title = item.title
    item.delete()
    messages.success(request, f"Item '{title}' has been deleted.")
    return redirect('item_list')

@login_required
def report_lost(request):
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.user = request.user
            item.status = 'Lost'
            item.save()
            messages.success(request, "Lost item reported successfully!")
            return redirect('dashboard')
    else:
        form = ItemForm(initial={'status': 'Lost'})
    return render(request, 'core/report_item.html', {'form': form, 'status': 'Lost'})

@login_required
def report_found(request):
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.user = request.user
            item.status = 'Found'
            item.save()
            messages.success(request, "Found item reported successfully!")
            return redirect('dashboard')
    else:
        form = ItemForm(initial={'status': 'Found'})
    return render(request, 'core/report_item.html', {'form': form, 'status': 'Found'})

def item_list(request):
    query = request.GET.get('q', '')
    category = request.GET.get('category', '')
    status = request.GET.get('status', '')
    date_filter = request.GET.get('date', '')
    
    items = Item.objects.filter(lifecycle_status='Active').order_by('-created_at')
    
    if query:
        items = items.filter(Q(title__icontains=query) | Q(description__icontains=query) | Q(location__icontains=query))
    if category:
        items = items.filter(category=category)
    if status:
        items = items.filter(status=status)
    if date_filter:
        items = items.filter(date=date_filter)
        
    paginator = Paginator(items, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
        
    return render(request, 'core/item_list.html', {
        'page_obj': page_obj,
        'query': query,
        'categories': Item.CATEGORY_CHOICES,
        'status_filter': status,
        'category_filter': category,
        'date_filter': date_filter,
    })

def item_detail(request, pk):
    item = get_object_or_404(Item, pk=pk)
    matches = get_matches(item)
    user_claim = None
    if request.user.is_authenticated:
        user_claim = Claim.objects.filter(item=item, user=request.user).first()
        
    return render(request, 'core/item_detail.html', {
        'item': item,
        'matches': matches,
        'user_claim': user_claim,
    })

@login_required
def claim_item(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if item.user == request.user:
        messages.error(request, "You cannot claim your own item.")
        return redirect('item_detail', pk=item.pk)
    
    if item.is_resolved or item.lifecycle_status != 'Active':
        messages.error(request, "This item is not available for claiming.")
        return redirect('item_detail', pk=item.pk)

    existing_claim = Claim.objects.filter(item=item, user=request.user).first()
    if existing_claim:
        messages.info(request, "You have already submitted a claim for this item.")
        return redirect('item_detail', pk=item.pk)

    if request.method == 'POST':
        message = request.POST.get('message', '')
        additional_details = request.POST.get('additional_details', '')
        if message:
            Claim.objects.create(
                item=item, 
                user=request.user, 
                message=message,
                additional_details=additional_details
            )
            item.lifecycle_status = 'Under Review'
            item.save()
            messages.success(request, "Your claim has been submitted successfully.")
            return redirect('item_detail', pk=item.pk)
        else:
            messages.error(request, "Please provide proof/details for your claim.")

    return render(request, 'core/claim_form.html', {'item': item})

@login_required
def profile(request):
    lost_items = Item.objects.filter(user=request.user, status='Lost').order_by('-created_at')
    found_items = Item.objects.filter(user=request.user, status='Found').order_by('-created_at')
    return render(request, 'core/profile.html', {
        'lost_items': lost_items,
        'found_items': found_items,
    })

@login_required
def matches_view(request):
    user_items = Item.objects.filter(user=request.user, lifecycle_status='Active')
    all_matches = []
    
    for item in user_items:
        matches = get_matches(item)
        if matches:
            for match in matches:
                all_matches.append({
                    'my_item': item,
                    'matched_item': match,
                    'reason': f"Based on our smart matching algorithm"
                })
    
    return render(request, 'core/matches.html', {
        'matches': all_matches,
    })
