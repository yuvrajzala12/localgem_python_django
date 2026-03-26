from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import logout
from .decorators import role_required
from .models import talentprofile, Booking, Review
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.views.decorators.csrf import csrf_exempt   
from django.http import JsonResponse                  
from django.conf import settings                      
from razorpay import Client as RazorpayClient 
import razorpay
import json

# Create your views here.
# @login_required(login_url ="login")

# ── HELPER ────────────────────────────────────────────────────────────────────
def get_talent_profile(user):
    full_name = f"{user.firstname or ''} {user.lastname or ''}".strip()
    profile = talentprofile.objects.filter(name=full_name).first()
    if not profile:
        profile = talentprofile.objects.filter(name=user.email).first()
    return profile
 
def get_razorpay_client():
    return RazorpayClient(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )
 

@login_required(login_url='login')
def homeview(request):
    talents = talentprofile.objects.all()
 
    # Filters from GET params
    city        = request.GET.get('city', '').strip()
    skill       = request.GET.get('skill', '').strip()
    availability = request.GET.get('availability', '').strip()
 
    if city:
        talents = talents.filter(location__icontains=city)
    if skill:
        talents = talents.filter(skill_type__icontains=skill)
    if availability:
        talents = talents.filter(availability__icontains=availability)
 
    # Get unique values for filter dropdowns
    all_cities  = talentprofile.objects.exclude(location='').values_list('location', flat=True).distinct()
    all_skills  = talentprofile.objects.exclude(skill_type='').values_list('skill_type', flat=True).distinct()
 
    context = {
        'talents':        talents,
        'all_cities':     all_cities,
        'all_skills':     all_skills,
        'filter_city':    city,
        'filter_skill':   skill,
        'filter_avail':   availability,
    }
    return render(request, 'profile/home.html', context)
 
 


@role_required(allowed_roles=["admin"])
def admindashboardview(request):
    from django.contrib.auth import get_user_model
    User = get_user_model()

    if request.method == "POST":
        action    = request.POST.get('action')
        talent_id = request.POST.get('talent_id')
        booking_id = request.POST.get('booking_id')
 
        # Verify / unverify talent
        if talent_id and action in ['verify', 'unverify']:
            t = talentprofile.objects.filter(id=talent_id).first()
            if t:
                t.is_verified = (action == 'verify')
                t.save()
                messages.success(request, f"{'Verified' if action == 'verify' else 'Unverified'}: {t.name}")
 
        # Change booking status
        elif booking_id and action in ['set_pending', 'set_confirmed', 'set_completed', 'set_cancelled']:
            b = Booking.objects.filter(id=booking_id).first()
            if b:
                status_map = {
                    'set_pending':   'pending',
                    'set_confirmed': 'confirmed',
                    'set_completed': 'completed',
                    'set_cancelled': 'cancelled',
                }
                b.status = status_map[action]
                b.save()
                messages.success(request, f"Booking status updated to {b.status}.")
 
        return redirect('admin_dashboard')
 
    all_talents  = talentprofile.objects.all()
    all_clients  = User.objects.filter(role='client')
    all_bookings = Booking.objects.select_related('talent', 'client').order_by('-created_at')
    confirmed_bookings = all_bookings.filter(status='confirmed')
    total_revenue      = confirmed_bookings.aggregate(total=Sum('price'))['total'] or 0

    # Chart data — bookings per status
    status_counts = {
        'pending':   all_bookings.filter(status='pending').count(),
        'confirmed': all_bookings.filter(status='confirmed').count(),
        'completed': all_bookings.filter(status='completed').count(),
        'cancelled': all_bookings.filter(status='cancelled').count(),
    }
 
    context = {
        'all_talents':         all_talents,
        'all_clients':         all_clients,
        'all_bookings':        all_bookings,
        'total_talents':       all_talents.count(),
        'total_clients':       all_clients.count(),
        'total_bookings':      all_bookings.count(),
        'total_confirmed':     confirmed_bookings.count(),
        'total_revenue':    total_revenue,
        'verified_count':   all_talents.filter(is_verified=True).count(),
        'status_counts':    status_counts,
    }
    return render(request,"profile/admin/adminDB.html", context)

# @login_required(login_url="login")
@role_required(allowed_roles=["talent"])
def talentdashboardview(request):
    profile = get_talent_profile(request.user)
    
    bookings        = Booking.objects.filter(talent=profile).order_by('-created_at') if profile else []
    reviews         = Review.objects.filter(talent=profile).order_by('-created_at') if profile else []
    pending_count   = bookings.filter(status='pending').count()   if profile else 0
    confirmed_count = bookings.filter(status='confirmed').count() if profile else 0
    completed_count = bookings.filter(status='completed').count() if profile else 0
 

    context = {
        'profile':         profile,
        'bookings':        bookings[:5] if profile else [],
        'reviews':         reviews[:4] if profile else [],
        'pending_count':   pending_count,
        'confirmed_count': confirmed_count,
        'completed_count': completed_count,
        'total_bookings':  bookings.count() if profile else 0,
        'total_reviews':   reviews.count()  if profile else 0,
        'avg_rating':      profile.rating   if profile else 0.0,
    }
    return render(request,"profile/talent/talentDB.html", context)

@role_required(allowed_roles=["talent"])
def talent_manage_bookings(request):
    profile = get_talent_profile(request.user)
 
    if request.method == "POST":
        booking_id = request.POST.get('booking_id')
        action     = request.POST.get('action')
        if booking_id and action in ['confirm', 'reject', 'complete']:
            booking = Booking.objects.filter(id=booking_id, talent=profile).first()
            if booking:
                if action == 'confirm' and booking.status == 'pending':
                    booking.status = 'confirmed'
                    booking.save()
                    messages.success(request, f'Booking confirmed for {booking.client.firstname}!')
                elif action == 'reject' and booking.status == 'pending':
                    booking.status = 'cancelled'
                    booking.save()
                    messages.success(request, f'Booking rejected for {booking.client.firstname}.')
                elif action == 'complete' and booking.status == 'confirmed':
                    booking.status = 'completed'
                    booking.save()
                    messages.success(request, 'Booking marked as completed!')
        return redirect('talent_manage_bookings')
 
    all_bookings    = Booking.objects.filter(talent=profile).select_related('client').order_by('-created_at') if profile else []
    pending_count   = all_bookings.filter(status='pending').count()   if profile else 0
    confirmed_count = all_bookings.filter(status='confirmed').count() if profile else 0
    completed_count = all_bookings.filter(status='completed').count() if profile else 0
    cancelled_count = all_bookings.filter(status='cancelled').count() if profile else 0
 
    context = {
        'profile':         profile,
        'all_bookings':    all_bookings,
        'pending_count':   pending_count,
        'confirmed_count': confirmed_count,
        'completed_count': completed_count,
        'cancelled_count': cancelled_count,
    }
    return render(request, 'profile/talent/manage_bookings.html', context)
 
 


# @login_required(login_url="login")
@role_required(allowed_roles=["client"])
def clientdashboardview(request):
    # Handle cancel booking POST
    if request.method == "POST":
        action     = request.POST.get('action')
        booking_id = request.POST.get('booking_id')
 
        if action == 'cancel' and booking_id:
            booking = Booking.objects.filter(id=booking_id, client=request.user).first()
            if booking and booking.status == 'pending':
                booking.status = 'cancelled'
                booking.save()
                messages.success(request, 'Booking cancelled successfully.')
            else:
                messages.error(request, 'Only pending bookings can be cancelled.')
 
        elif action == 'review' and booking_id:
            booking = Booking.objects.filter(id=booking_id, client=request.user).first()
            if booking and booking.status == 'completed':
                rating      = request.POST.get('rating')
                review_text = request.POST.get('review_text', '')
                if rating:
                    # prevent duplicate review
                    already = Review.objects.filter(talent=booking.talent, reviewer=request.user).exists()
                    if not already:
                        Review.objects.create(
                            talent=booking.talent,
                            reviewer=request.user,
                            rating=float(rating),
                            review_text=review_text
                        )

                        # Auto-update talent average rating
                        all_reviews = Review.objects.filter(talent=booking.talent)
                        avg = sum(r.rating for r in all_reviews) / all_reviews.count()
                        booking.talent.rating = round(avg, 1)
                        booking.talent.save()

                        messages.success(request, 'Review submitted! Thank you.')
        return redirect('client_dashboard')
 
    my_bookings   = Booking.objects.filter(client=request.user).select_related('talent').order_by('-created_at')
    total_spent     = my_bookings.filter(is_paid=True).aggregate(total=Sum('price'))['total'] or 0
    pending_count = my_bookings.filter(status='pending').count()
    confirmed_count = my_bookings.filter(status='confirmed').count()
    completed_count = my_bookings.filter(status='completed').count()
 
    # Which bookings already have a review from this client
    reviewed_talent_ids = Review.objects.filter(reviewer=request.user).values_list('talent_id', flat=True)
 
    context = {
        'my_bookings':        my_bookings,
        'total_spent':        total_spent,
        'total_bookings':     my_bookings.count(),
        'pending_count':      pending_count,
        'confirmed_count':    confirmed_count,
        'completed_count':    completed_count,
        'reviewed_talent_ids': list(reviewed_talent_ids),
    }
    return render(request, "profile/client/clientDB.html", context)

# ── TALENT DETAIL PAGE ────────────────────────────────────────────────────────
@login_required(login_url='login')
def talent_detail(request, talent_id):
    talent  = get_object_or_404(talentprofile, id=talent_id)
    reviews = Review.objects.filter(talent=talent).order_by('-created_at')
    context = {
        'talent':  talent,
        'reviews': reviews,
    }
    return render(request, 'profile/talent/talent_detail.html', context)



# ── BOOK TALENT ───────────────────────────────────────────────────────────────
@role_required(allowed_roles=["client"])
def book_talent(request, talent_id):
    talent = get_object_or_404(talentprofile, id=talent_id)
 
    if request.method == "POST":
        event_date = request.POST.get('event_date')
        price      = request.POST.get('price', '0')
        note       = request.POST.get('note', '')
 
        if not event_date:
            messages.error(request, 'Please select an event date.')
            return render(request, 'profile/book_talent.html', {'talent': talent})
        
        price = talent.price_per_booking  # ← CHANGED: use talent's fixed price
 
        # Create booking with pending + unpaid status
        booking = Booking.objects.create(
            talent=talent,
            client=request.user,
            event_date=event_date,
            price=price,
            note=note,
            status='pending',
            is_paid=False  
        )

        try:
            client = get_razorpay_client()
            amount_paise = int(price * 100)  # ← NEW: Razorpay needs paise not rupees
            razorpay_order = client.order.create({
                'amount':   amount_paise,
                'currency': settings.RAZORPAY_CURRENCY,
                'receipt':  f'booking_{booking.id}',
                'notes': {
                    'booking_id': str(booking.id),
                    'talent':     talent.name,
                    'client':     request.user.email,
                }
            })
            booking.razorpay_order_id = razorpay_order['id']  
            booking.save()
 
            context = {
                'talent':         talent,
                'booking':        booking,
                'razorpay_key':   settings.RAZORPAY_KEY_ID,   
                'razorpay_order': razorpay_order,              
                'amount':         amount_paise,                
                'amount_display': price,                      
                'client_name':    f"{request.user.firstname} {request.user.lastname}",
                'client_email':   request.user.email,
            }
            return render(request, 'profile/client/payment.html', context)  # ← CHANGED: goes to payment page
 
        except ValueError:
            messages.error(request, 'Please enter a valid price.')
            return render(request, 'profile/book_talent.html', {'talent': talent})
 
    
 
    return render(request, 'profile/client/book_talent.html', {'talent': talent})
 
@csrf_exempt
def payment_verify(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            razorpay_order_id   = data.get('razorpay_order_id')
            razorpay_payment_id = data.get('razorpay_payment_id')
            razorpay_signature  = data.get('razorpay_signature')
 
            client = get_razorpay_client()
 
            # Verify signature — confirms payment is genuine and not tampered
            params = {
                'razorpay_order_id':   razorpay_order_id,
                'razorpay_payment_id': razorpay_payment_id,
                'razorpay_signature':  razorpay_signature,
            }
            client.utility.verify_payment_signature(params)
 
            # Payment verified — mark booking as paid and confirmed
            booking = Booking.objects.get(razorpay_order_id=razorpay_order_id)
            booking.razorpay_payment_id = razorpay_payment_id  # ← NEW
            booking.is_paid  = True       # ← NEW
            booking.status   = 'confirmed' # ← NEW: auto-confirm after payment
            booking.save()
 
            return JsonResponse({'status': 'success', 'booking_id': booking.id})
 
        except razorpay.errors.SignatureVerificationError:
            return JsonResponse({'status': 'failed', 'message': 'Payment verification failed.'}, status=400)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
 
    return JsonResponse({'status': 'error'}, status=405)
 
  
 
# ── BOOKING CONFIRMATION ──────────────────────────────────────────────────────
@login_required(login_url='login')
def booking_confirmation(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, client=request.user)
    return render(request, 'profile/client/booking_confirmation.html', {'booking': booking})
 

@role_required(allowed_roles=["talent"])
def talent_edit_profile(request):
    profile = get_talent_profile(request.user)
    if not profile:
        full_name = f"{request.user.firstname or ''} {request.user.lastname or ''}".strip()
        profile   = talentprofile.objects.create(name=full_name or request.user.email)  

    if request.method == "POST":
        profile.name         = request.POST.get('name', profile.name)
        profile.skill_type   = request.POST.get('skill_type', profile.skill_type)
        profile.bio          = request.POST.get('bio', profile.bio)
        profile.experience   = request.POST.get('experience', profile.experience)
        profile.location     = request.POST.get('location', profile.location)
        profile.availability = request.POST.get('availability', profile.availability)

        try:
            price = float(request.POST.get('price_per_booking', profile.price_per_booking))
            profile.price_per_booking = price
        except ValueError:
            pass

        if 'talentimage' in request.FILES:
            profile.talentimage = request.FILES['talentimage']
        if 'proof_video' in request.FILES:
            profile.proof_video = request.FILES['proof_video']    
        profile.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('talent_dashboard')
    return render(request, "profile/talent/edit_profile.html", {'profile': profile})
 
 
def logoutview(request):
    logout(request)
    return redirect('login')