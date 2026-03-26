from django.shortcuts import render,redirect
from .forms import usersignupform,userloginform
from django.contrib.auth import authenticate,login
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth import get_user_model

# Create your views here.
def usersignupview(request):
    if request.method == "POST":
        form = usersignupform(request.POST or None )
        if form.is_valid():
            # Save user but don't commit yet
            new_user = form.save(commit=False)
 
            # Manually grab firstname, lastname, gender from POST
            # because the custom HTML inputs send them directly
            new_user.firstname = request.POST.get('firstname', '').strip() 
            new_user.lastname  = request.POST.get('lastname',  '').strip() 
            new_user.gender    = request.POST.get('gender',    '').strip() 
            new_user.role      = request.POST.get('role',      'client').strip()
            new_user.save()

            print(f"USER CREATED: {new_user.email} | {new_user.firstname} | {new_user.role}")

 
            # Send welcome email
            try:
                send_mail(
                    subject="Welcome to LocalGems",
                    message=f"Hi {new_user.firstname}, welcome to LocalGems!",
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[new_user.email]
                )
            except Exception:
                pass  # Don't break signup if email fails
 
            return redirect('login')
        else:
            print("SIGNUP FORM ERRORS:", form.errors)
            return render(request, 'core/signup.html', {'form': form})
    else:
        form = usersignupform()
        return render(request, 'core/signup.html', {'form': form})
    

def userloginview(request):
    if request.method == "POST":
        form = userloginform(request.POST or None)
        if form.is_valid():
           
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = authenticate(request,email = email, password = password)

            if user is not None:
                if not user.is_active:
                    return render(request, 'core/login.html', {
                        'form': form,
                        'error': 'Your account has been disabled.'
                    })
                login(request, user)
                # ALL roles go to home page first
                return redirect('home')
            else:
                return render(request, 'core/login.html', {
                    'form': form,
                    'error': 'Invalid email or password. Please try again.'
                })
        else:
            return render(request, 'core/login.html', {'form': form})


    else:
        form = userloginform()
        return render(request,'core/login.html',{'form':form})        

def password_reset_view(request):
    if request.method == "POST":
        email = request.POST.get('email', '').strip()
        User  = get_user_model()
        user  = User.objects.filter(email=email).first()
        if user:
            # Generate a simple new password
            import random, string
            new_password = ''.join(random.choices(string.ascii_letters + string.digits, k=10))
            user.set_password(new_password)
            user.save()
            try:
                send_mail(
                    subject="LocalGems — Password Reset",
                    message=f"Hi {user.firstname},\n\nYour new password is: {new_password}\n\nPlease login and change it immediately.\n\nLocalGems Team",
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[email]
                )
            except Exception:
                pass
        # Always redirect to done page (don't reveal if email exists)
        return redirect('password_reset_done')
    return render(request, 'core/password_reset.html')
 
 
def password_reset_done_view(request):
    return render(request, 'core/password_reset_done.html')
     