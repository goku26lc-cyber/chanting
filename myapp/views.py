from datetime import datetime, timedelta
from django.shortcuts import redirect, render
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User, Group
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.contrib.auth.hashers import check_password
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
from django.utils.crypto import get_random_string
from myapp.models import *
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authtoken.models import Token
from django.db.models import Q, Sum
import random
from django.conf import settings

from .serializers import *

def login_get(request):
    return render(request, 'login-1.html')

def login_post(request):
    username = request.POST.get('username')
    password = request.POST.get('password')
    print(username, password)
    user = authenticate(request, username=username, password=password)
    if user is not None:
        login(request, user)
        print(user)
        if user.is_superuser:
            return redirect('/myapp/homepage/')
        if user.groups.filter(name='Guru').exists():
            return redirect('/myapp/guru_homepage/') 
        else:
            return redirect('/myapp/login_get/')
        
    else:
        return redirect('/myapp/login_get/')
    
def homepage(request):
    return render(request, 'admin/homepage.html')




@login_required(login_url='/myapp/login_get/')
@never_cache
def add_guru(request):
    return render(request, 'admin/addguru.html')

@login_required(login_url='/myapp/login_get/')
@never_cache
def add_guru_post(request):

    name = request.POST['name']
    email = request.POST['email']
    phone = request.POST['phone']
    dob = request.POST['dob']
    gender = request.POST['gender']
    description = request.POST['description']
    place = request.POST['place']
    pin = request.POST['pin']
    post = request.POST['post']
    district = request.POST['district']
    state = request.POST['state']

    photo = request.FILES['photo']
    
    
    if User.objects.filter(username=email).exists():
        return HttpResponse('''<script>alert('Email already exists');window.location='/myapp/add_guru/'</script>''')

    # Upload Photo
    fs = FileSystemStorage()

    filename = datetime.now().strftime("%Y%m%d%H%M%S") + ".jpg"

    fs.save(filename, photo)

    photo_path = fs.url(filename)

    # Generate Random Password
    password = get_random_string(
        length=8,
        allowed_chars='ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789'
    )

    # Create Login User
    user = User.objects.create_user(
        username=email,
        email=email,
        password=password
    )

    guru_group = Group.objects.get(name='Guru')

    user.groups.add(guru_group)

    user.save()

    # Save Guru
    guru = Guru()

    guru.name = name
    guru.email = email
    guru.phone = phone
    guru.dob = dob
    guru.gender = gender
    guru.description = description
    guru.place = place
    guru.pin = pin
    guru.post = post
    guru.district = district
    guru.state = state
    guru.photo = photo_path
    guru.AUTHUSER = user

    guru.save()

    # Send Login Credentials Email
    subject = "Yathisha Chanting - Guru Account Created"

    message = f"""
Namaste {name},

Welcome to Yathisha Chanting.

Your Guru Account has been created successfully.

----------------------------------
LOGIN DETAILS
----------------------------------

Username : {email}

Password : {password}

----------------------------------

Please login and change your password immediately after first login.

May Divine Blessings Guide Your Spiritual Journey.

🕉 Yathisha Chanting Team
"""

    try:

        send_mail(
            subject,
            message,
            settings.EMAIL_HOST_USER,
            [email],
            fail_silently=False
        )

        print("Mail Sent Successfully")

    except Exception as e:

        print("Mail Error :", e)

    return redirect('/myapp/homepage/')


@login_required(login_url='/myapp/login_get/')
@never_cache
def view_guru(request):
    gurus = Guru.objects.all()
    return render(request, "admin/view_guru.html", {"gurus": gurus})


@login_required(login_url='/myapp/login_get/')
@never_cache
def review_guru(request, id):
    guru = Guru.objects.get(id=id)
    reviews = Review.objects.filter(GURU_id=id)

    return render(
        request,
        'admin/view_review_guru.html',
        {
            'guru': guru,
            'reviews': reviews
        }
    )

@login_required(login_url='/myapp/login_get/')
@never_cache
def edit_guru(request, id):
    guru = Guru.objects.get(id=id)
    return render(request, "admin/edit_guru.html", {"guru": guru})

@login_required(login_url='/myapp/login_get/')
@never_cache
def edit_guru_post(request):
    name = request.POST['name']
    email = request.POST['email']
    phone = request.POST['phone']       
    dob = request.POST['dob']
    place = request.POST['place']
    pin = request.POST['pin']
    post = request.POST['post']
    district = request.POST['district']
    state = request.POST['state']
    id = request.POST['id']
    a = Guru.objects.get(id=id)
    
    if 'photo' in request.FILES:
       photo = request.FILES['photo'] 
       fs = FileSystemStorage()
       date = datetime.now().strftime("%Y%m%d%H%M%S") + ".jpg"
       fs.save(date, photo) 
       path = fs.url(date) 
       a.photo = path
       a.save()
    
    a.name=name
    a.email=email
    a.phone=phone
    a.dob=dob
    a.place=place
    a.pin=pin
    a.post=post
    a.district=district
    a.state=state
    a.save()
    return redirect('/myapp/homepage/')

@login_required(login_url='/myapp/login_get/')
@never_cache
def delete_guru(request, id):
    Guru.objects.get(AUTHUSER_id=id).delete()
    User.objects.get(id=id).delete()
    return redirect('/myapp/view_guru/')


@login_required(login_url='/myapp/login_get/')
@never_cache
def view_users(request):
    users = Users.objects.all()
    return render(request, 'admin/view_user.html', {'users': users})



@login_required(login_url='/myapp/login_get/')
@never_cache
def changepassword_get(request):
    return render(request,'admin/changepassword.html')

@login_required(login_url='/myapp/login_get/')
@never_cache
def changepassword_post(request):
    cpass=request.POST['current_pass']
    npass=request.POST['new_pass']
    conpass=request.POST['confirm_pass']
    user = request.user
    print(user)
    if check_password(cpass,request.user.password):
        if npass==conpass:
            user.set_password(conpass)
            user.save()
            return redirect('/myapp/login_get/')
        else:
            return redirect('/myapp/changepassword_get/')
    else:
        return redirect('/myapp/changepassword_get/')


@login_required(login_url='/myapp/login_get/')
@never_cache
def view_complaints(request):
    complaints = Complaint.objects.all().order_by('-id')
    return render(request, 'admin/view_complaints.html', {'complaints': complaints})

@login_required(login_url='/myapp/login_get/')
@never_cache
def reply_complaint(request, id):
    complaint = Complaint.objects.get(id=id)
    return render(request, 'admin/reply_complaint.html', {'complaint': complaint})


@login_required(login_url='/myapp/login_get/')
@never_cache
def reply_complaint_post(request):
    complaint_id = request.POST['complaint_id']
    reply = request.POST['reply']

    complaint = Complaint.objects.get(id=complaint_id)
    complaint.reply = reply
    complaint.status = "Replied"
    complaint.save()

    return redirect('/myapp/view_complaints/')


@login_required(login_url='/myapp/login_get/')
@never_cache
def logout_get(request):
    logout(request)
    return redirect('/myapp/login_get/')


############################## Guru Views #############################


@login_required(login_url='/myapp/login_get/')
@never_cache
def guru_homepage(request):
    return render(request, 'guru/guruhome.html')


@login_required(login_url='/myapp/login_get/')
@never_cache
def guru_profile(request):
    
    guru = Guru.objects.get(
        AUTHUSER=request.user
    )

    return render(
        request,
        'guru/profile.html',
        {'guru': guru}
    )


@login_required(login_url='/myapp/login_get/')
@never_cache
def edit_guru_profile(request):

    guru = Guru.objects.get(
        AUTHUSER=request.user
    )

    return render(
        request,
        'guru/edit_profile.html',
        {'guru': guru}
    )
    
    
  
@login_required(login_url='/myapp/login_get/')
@never_cache
def edit_guru_profile_post(request):

    guru = Guru.objects.get(
        AUTHUSER=request.user
    )

    guru.name = request.POST['name']
    guru.email = request.POST['email']
    guru.phone = request.POST['phone']
    guru.dob = request.POST['dob']
    guru.place = request.POST['place']
    guru.pin = request.POST['pin']
    guru.post = request.POST['post']
    guru.district = request.POST['district']
    guru.state = request.POST['state']

    if 'photo' in request.FILES:

        photo = request.FILES['photo']
        fs = FileSystemStorage()
        filename = datetime.now().strftime("%Y%m%d%H%M%S") + ".jpg"
        fs.save(filename, photo)
        guru.photo = fs.url(filename)
    guru.save()

    return redirect('/myapp/guru_profile/')    

@login_required(login_url='/myapp/login_get/')
@never_cache
def add_mantra(request):
    return render(request, 'guru/addmantra.html')

@login_required(login_url='/myapp/login_get/')
@never_cache
def add_mantra_post(request):

    title = request.POST['title']
    mantra_text = request.POST['mantra_text']
    description = request.POST['description']
    daily_limit = request.POST['daily_limit']
    language = request.POST['language']
    deity = request.POST['deity']
    meaning = request.POST['meaning']
    total_count_goal = request.POST['total_count_goal']
    order = request.POST['order']

    a = Mantra()

    a.title = title
    a.mantra_text = mantra_text
    a.description = description

    a.daily_limit = daily_limit
    a.language = language
    a.deity = deity
    a.meaning = meaning
    a.total_count_goal = total_count_goal
    a.order = order

    a.GURU = Guru.objects.get(AUTHUSER=request.user)

    a.save()

    return redirect('/myapp/view_mantra/')

@login_required(login_url='/myapp/login_get/')
@never_cache
def view_mantra(request):

    mantras = Mantra.objects.filter(
        GURU__AUTHUSER=request.user
    )

    return render(request, "guru/view_mantra.html", {
        "mantras": mantras
    })


@login_required(login_url='/myapp/login_get/')
@never_cache
def edit_mantra(request, id):

    mantra = Mantra.objects.get(id=id)

    return render(request, 'guru/editmantra.html', {
        'mantra': mantra
    })


@login_required(login_url='/myapp/login_get/')
@never_cache
def update_mantra_post(request):

    id = request.POST['id']

    mantra = Mantra.objects.get(id=id)

    mantra.title = request.POST['title']
    mantra.mantra_text = request.POST['mantra_text']
    mantra.description = request.POST['description']

    mantra.daily_limit = request.POST['daily_limit']
    mantra.language = request.POST['language']
    mantra.deity = request.POST['deity']
    mantra.meaning = request.POST['meaning']
    mantra.total_count_goal = request.POST['total_count_goal']
    mantra.order = request.POST['order']

    mantra.save()

    return redirect('/myapp/view_mantra/')

@login_required(login_url='/myapp/login_get/')
@never_cache
def delete_mantra(request, id):

    Mantra.objects.get(id=id).delete()

    return redirect('/myapp/view_mantra/')

@login_required(login_url='/myapp/login_get/')
@never_cache
def add_video(request):
    return render(request, 'guru/addvideo.html')


@login_required(login_url='/myapp/login_get/')
@never_cache
def add_video_post(request):
    title = request.POST['title']
    video = request.FILES['video']
    description = request.POST['description']
    
    fs = FileSystemStorage()
    filename = datetime.now().strftime("%Y%m%d%H%M%S") + ".mp4"
    fs.save(filename, video)
    path = fs.url(filename)
    
    a=Video()
    a.title=title
    a.video=path
    a.description=description
    a.GURU=Guru.objects.get(AUTHUSER=request.user)
    a.save()
    return redirect('/myapp/guru_homepage/')

@login_required(login_url='/myapp/login_get/')
@never_cache
def view_video(request):
    videos = Video.objects.filter(GURU__AUTHUSER=request.user)
    return render(request, "guru/view_video.html", {"videos": videos})

@login_required(login_url='/myapp/login_get/')
@never_cache
def edit_video_get(request, id):
    video = Video.objects.get(id=id)
    return render(request, 'guru/editvideo.html', {'video': video})

@login_required(login_url='/myapp/login_get/')
@never_cache
def edit_video_post(request):
    id = request.POST['id']
    title = request.POST['title']
    description = request.POST['description']

    a = Video.objects.get(id=id)
    a.title = title
    a.description = description

    if 'video' in request.FILES:
        video = request.FILES['video']
        fs = FileSystemStorage()
        filename = datetime.now().strftime("%Y%m%d%H%M%S") + ".mp4"
        fs.save(filename, video)
        a.video = fs.url(filename)

    a.save()
    return redirect('/myapp/guru_homepage/')

@login_required(login_url='/myapp/login_get/')
@never_cache
def delete_video(request, id):
    Video.objects.get(id=id).delete()
    return redirect('/myapp/view_video/')

@login_required(login_url='/myapp/login_get/')
@never_cache
def view_requests(request):

    guru = Guru.objects.get( AUTHUSER=request.user)

    requests = Request_for_guru.objects.filter(
        GURU=guru,
        status='pending'
    )

    return render(
        request,
        'guru/view_requests.html',
        {'requests': requests}
    )

@login_required(login_url='/myapp/login_get/')
@never_cache
def guru_approve_request(request, id):

    req = Request_for_guru.objects.get(id=id)

    req.status = "approved"
    req.apr_date = datetime.now().date()

    req.save()

    return redirect('/myapp/view_requests/')


@login_required(login_url='/myapp/login_get/')
@never_cache
def guru_reject_request(request, id):

    req = Request_for_guru.objects.get(id=id)

    req.status = "rejected"
    req.apr_date = datetime.now().date()

    req.save()

    return redirect('/myapp/view_requests/')

@login_required(login_url='/myapp/login_get/')
@never_cache
def view_approved_users(request):

    guru = Guru.objects.get(
        AUTHUSER=request.user
    )

    approved_users = Request_for_guru.objects.filter(
        GURU=guru,
        status="approved"
    )

    return render(
        request,
        'guru/view_approved_users.html',
        {'approved_users': approved_users}
    )
    

@login_required(login_url='/myapp/login_get/')
@never_cache
def chat1(request,id):
    print(id)
    request.session["userid"] = id
    cid = str(request.session["userid"])
    print(cid)
    request.session["new"] = cid
    qry = Users.objects.get(AUTHUSER_id=cid)

    return render(request, "guru/Chat.html", {'photo': qry.photo, 'name': qry.name, 'toid': cid})


@login_required(login_url='/myapp/login_get/')
@never_cache
def chat_view(request):
    fromid = request.user.id
    toid = request.session["userid"]
    qry = Users.objects.get(AUTHUSER_id=request.session["userid"])
    from django.db.models import Q

    res = Chat.objects.filter(Q(FROMID_id=fromid, TOID_id=toid) | Q(FROMID_id=toid, TOID_id=fromid))
    l = []

    for i in res:
        l.append({"id": i.id, "message": i.message, "to": i.TOID_id, "date": i.date_time, "from": i.FROMID_id})

    return JsonResponse({'photo': qry.photo, "data": l, 'name': qry.name, 'toid': request.session["userid"]})


@login_required(login_url='/myapp/login_get/')
@never_cache
def chat_send(request, msg):
    lid = request.user.id
    toid = request.session["userid"]
    message = msg

    import datetime
    d = datetime.datetime.now().date()
    chatobt = Chat()
    chatobt.message = message
    chatobt.TOID_id = toid
    chatobt.FROMID_id = lid
    chatobt.date_time = d
    chatobt.save()

    return JsonResponse({"status": "ok"})



#############################user

# @csrf_exempt
# def user_signup(request):
#     name = request.POST['name']
#     email = request.POST['email']
#     phone_no = request.POST['phone_no']
#     Gender = request.POST['Gender']
#     Place = request.POST['place']
#     District = request.POST['District']
#     Post = request.POST['Post']
#     PinCode = request.POST['PinCode']
#     DOB = request.POST['DOB']
#     photo = request.FILES['photo']
#     state = request.POST['state']
#     country = request.POST['country']
#     password = request.POST['password']
#     confirm_password = request.POST['confirm_password']
#     birth_star = request.POST['birth_star']
    
#     print(name, email, phone_no, Gender, Place, District, Post, PinCode, DOB, state, country, password, confirm_password, birth_star)   
#     print(photo)
#     print("kkkkkkkkkkkkkkkkkkk")

#     if password != confirm_password:
#         return JsonResponse({'status': 'no', 'message': 'Password Mismatch'})
    
#     print("rrrrrrrrrrrrrrrrrrrrrr")
#     if User.objects.filter(username=email).exists():
#         return JsonResponse({'status': 'no', 'message': 'Email already exists'})
    
#     print("ttttttttttttttttttt")
#     user = User.objects.create_user(username=email, password=password)
#     user.groups.add(Group.objects.get(name='User'))
#     user.save()
    
#     print("uuuuuuuuuuuuuuuuu")

#     fs = FileSystemStorage()
#     date = datetime.now().strftime('%Y%m%d%H%M%S') + '.jpg'
#     fs.save(date, photo)
#     path = fs.url(date)
    
#     print("vvvvvvvvvvvvvvvvvvv")

#     obj = Users()
#     obj.name = name
#     obj.email = email
#     obj.phone = phone_no  
#     obj.gender = Gender   
#     obj.state = state
#     obj.place = Place     
#     obj.district = District  
#     obj.post = Post      
#     obj.pin = PinCode     
#     obj.dob = DOB         
#     obj.photo = path
#     obj.birthstar = birth_star  
#     obj.country = country
#     obj.AUTHUSER = user   
#     obj.save()
#     return JsonResponse({'status': 'ok'})


# @csrf_exempt
# def user_login_post(request):
#     username = request.POST['Username']
#     password = request.POST['Password']

#     user = authenticate(username=username, password=password)
#     if user is not None:
#         if user.groups.filter(name='User').exists():
#             login(request, user)
#             return JsonResponse({'status': 'ok', 'lid': str(user.id)})
#         else:
#             return JsonResponse({'status': 'no', 'message': 'Not a user account'})
#     else:
#         return JsonResponse({'status': 'no', 'message': 'Invalid credentials'})


# @csrf_exempt
# def user_view_profile(request):
#     lid = request.POST['lid']
#     a = Users.objects.get(AUTHUSER=lid)  
#     return JsonResponse({
#         'status': 'ok',
#         'name': a.name,
#         'email': a.email,
#         'phone': a.phone,
#         'gender': a.gender,
#         'birth_star': a.birthstar,
#         'place': a.place,
#         'district': a.district,
#         'post': a.post,
#         'pin': a.pin,
#         'dob': a.dob,
#         'photo': a.photo,
#         'country': a.country,
#         'state': a.state,
#     })

# @csrf_exempt
# def user_view_count(request):
#     a = Guru.objects.all().count() 
#     b = Mantra.objects.all().count()
#     c = Video.objects.all().count() 
 

#     return JsonResponse({
#         'status': 'ok',
#         'guru': a,
#         'mantra': b,
#         'video': c,
#     })  


# def user_today_count(request):
#     if request.method == 'POST':
#         user_id = request.POST.get('user_id')
        
#         try:
#             user = Users.objects.get(id=user_id)
#             today = datetime.now().date()
            
#             # Sum all mantra counts for today
#             today_records = DailyChantingRecord.objects.filter(
#                 USER=user,
#                 date=today
#             )
            
#             total_count = today_records.aggregate(total=models.Sum('count'))['total'] or 0
            
#             return JsonResponse({
#                 'status': 'ok',
#                 'today_count': total_count,
#             })
#         except Users.DoesNotExist:
#             return JsonResponse({
#                 'status': 'error',
#                 'message': 'User not found',
#                 'today_count': 0,
#             })
    
#     return JsonResponse({
#         'status': 'error',
#         'message': 'Invalid request method',
#         'today_count': 0,
#     })


# @csrf_exempt
# def user_edit_profile(request):
#     name = request.POST['name']
#     email = request.POST['email']
#     phone_no = request.POST['phone_no']
#     Gender = request.POST['Gender']
#     Place = request.POST['place']
#     District = request.POST['District']
#     Post = request.POST['Post']
#     PinCode = request.POST['PinCode']
#     DOB = request.POST['DOB']
#     state = request.POST['state']
#     country = request.POST['country']
#     birth_star = request.POST['birth_star']
#     lid = request.POST['lid']

#     obj = Users.objects.get(AUTHUSER_id=lid)

#     if 'photo' in request.FILES:
#         photo = request.FILES['photo']
#         fs = FileSystemStorage()
#         filename = datetime.now().strftime('%Y%m%d%H%M%S') + ".jpg"
#         fs.save(filename, photo)
#         path = fs.url(filename)
#         obj.photo = path
#         obj.save()

#     obj.name = name
#     obj.email = email
#     obj.phone = phone_no
#     obj.gender = Gender
#     obj.state = state
#     obj.place = Place
#     obj.district = District
#     obj.country = country
#     obj.post = Post
#     obj.pin = PinCode
#     obj.dob = DOB
#     obj.birthstar = birth_star
#     obj.save()

#     return JsonResponse({'status': 'ok'})


# @csrf_exempt
# def user_view_guru(request):
#     data = Guru.objects.all()
#     l = []
#     for a in data:
#         l.append({
#             'id': a.id,
#             'name': a.name,
#             'email': a.email,
#             'phone': a.phone,
#             'place': a.place,
#             'district': a.district,
#             'post': a.post,
#             'description': a.description,
#             'pin': a.pin,
#             'dob': a.dob,
#             'photo': a.photo,
#             'state': a.state,
#         })
#     return JsonResponse({'status': 'ok', 'data': l})


# @csrf_exempt
# def user_send_request(request):
#     lid = request.POST['lid']
#     gid = request.POST['gid']

#     user = Users.objects.get(AUTHUSER_id=lid)
#     guru = Guru.objects.get(id=gid)

#     if Request_for_guru.objects.filter(USER=user, GURU=guru).exists():
#         return JsonResponse({
#             'status': 'Already Requested Wait for the Approval from Guru '
#         })

#     obj = Request_for_guru()
#     obj.USER = user
#     obj.GURU = guru
#     obj.req_date = datetime.now().date()
#     obj.apr_date = None
#     obj.status = 'pending'
#     obj.save()

#     return JsonResponse({
#         'status': 'ok'
#     })

# @csrf_exempt
# def user_view_approved_requests(request):
#     lid = request.POST['lid']
#     user = Users.objects.get(AUTHUSER_id=lid)
#     data = Request_for_guru.objects.filter(USER=user)
#     l = []
#     for i in data:
#         l.append({
#             'guru_name': i.GURU.name,
#             'guru_email': i.GURU.email,
#             'guru_phone': i.GURU.phone,
#             'guru_description': i.GURU.description,
#             'guru_dob': i.GURU.dob,
#             'guru_photo': i.GURU.photo,
#             'GLID': i.GURU.AUTHUSER.id,
#             'gid': i.GURU.id,
#             'status': i.status,
#             'req_date': i.req_date,
#             'apr_date': i.apr_date,
#         })

#     print(l)
#     return JsonResponse({'status': 'ok', 'data': l})


# @csrf_exempt
# def user_view_mantras(request):
#     if request.method == 'POST':
#         try:
#             guru_id = request.POST.get('gid')
#             user_id = request.POST.get('lid')
            
#             guru = Guru.objects.get(id=guru_id)
#             user = Users.objects.get(AUTHUSER_id=user_id)
            
#             mantras = Mantra.objects.filter(GURU=guru, is_active=True)
            
#             mantra_list = []
#             for mantra in mantras:
#                 progress, created = UserMantraProgress.objects.get_or_create(
#                     USER=user,
#                     MANTRA=mantra,
#                     defaults={'total_chanted': 0}
#                 )
                
#                 mantra_list.append({
#                     'id': mantra.id,
#                     'title': mantra.title,
#                     'mantra_text': mantra.mantra_text,
#                     'description': mantra.description,
#                     'language': mantra.language,
#                     'deity': mantra.deity,
#                     'meaning': mantra.meaning,
#                     'total_count_goal': mantra.total_count_goal,
#                     'daily_limit': mantra.daily_limit,
#                     'order': mantra.order,
#                     'total_chanted': progress.total_chanted,
#                     'is_completed': progress.is_completed,
#                     'progress_percentage': (progress.total_chanted / mantra.total_count_goal * 100) if mantra.total_count_goal > 0 else 0
#                 })
            
#             active_mantra = None
#             for mantra_data in mantra_list:
#                 if not mantra_data['is_completed']:
#                     active_mantra = mantra_data
#                     break
            
#             return JsonResponse({
#                 'status': 'ok',
#                 'data': mantra_list,
#                 'active_mantra': active_mantra
#             })
#         except Exception as e:
#             return JsonResponse({'status': 'error', 'message': str(e)})
    
#     return JsonResponse({'status': 'error', 'message': 'Invalid method'})

# @csrf_exempt
# def get_japa_status(request):
#     try:
#         user_id = request.POST.get('user_id')
#         mantra_id = request.POST.get('mantra_id')
        
#         user = Users.objects.get(AUTHUSER_id=user_id)
#         mantra = Mantra.objects.get(id=mantra_id)
        
#         progress, created = UserMantraProgress.objects.get_or_create(
#             USER=user,
#             MANTRA=mantra,
#             defaults={'total_chanted': 0}
#         )
        
#         # Get today's record
#         today = datetime.now().date()
#         daily_record, daily_created = DailyChantingRecord.objects.get_or_create(
#             USER=user,
#             MANTRA=mantra,
#             date=today,
#             defaults={'count': 0}
#         )
        
#         # Check if daily limit is reached
#         daily_limit_reached = daily_record.count >= mantra.daily_limit
#         mantra_completed = progress.is_completed
        
#         # Check if mantra is fully completed
#         if progress.total_chanted >= mantra.total_count_goal and not progress.is_completed:
#             progress.is_completed = True
#             progress.completed_at = datetime.now()
#             progress.save()
#             mantra_completed = True
        
#         return JsonResponse({
#             'status': 'ok',
#             'daily_limit': mantra.daily_limit,
#             'total_goal': mantra.total_count_goal,
#             'current_count': daily_record.count,
#             'total_chanted': progress.total_chanted,
#             'mantra_name': mantra.title,
#             'mantra_text': mantra.mantra_text,
#             'daily_limit_reached': daily_limit_reached,
#             'mantra_completed': mantra_completed,
#             'is_completed': progress.is_completed,
#             'progress_percentage': (progress.total_chanted / mantra.total_count_goal * 100) if mantra.total_count_goal > 0 else 0
#         })
#     except Exception as e:
#         return JsonResponse({
#             'status': 'error',
#             'message': str(e)
#         })

# @csrf_exempt
# def update_japa_count(request):
#     """Update japa count when user chants"""
#     try:
#         user_id = request.POST.get('user_id')
#         mantra_id = request.POST.get('mantra_id')
#         increment = int(request.POST.get('increment', 1))
#         timestamp = request.POST.get('timestamp')
        
#         user = Users.objects.get(AUTHUSER_id=user_id)
#         mantra = Mantra.objects.get(id=mantra_id)
#         today = datetime.now().date()
        
#         # Get or create progress
#         progress, _ = UserMantraProgress.objects.get_or_create(
#             USER=user,
#             MANTRA=mantra,
#             defaults={'total_chanted': 0}
#         )
        
#         # Check if mantra is already completed
#         if progress.is_completed:
#             return JsonResponse({
#                 'status': 'error',
#                 'message': 'Mantra already completed!',
#                 'mantra_completed': True
#             })
        
#         # Get or create daily record
#         daily_record, created = DailyChantingRecord.objects.get_or_create(
#             USER=user,
#             MANTRA=mantra,
#             date=today,
#             defaults={'count': 0}
#         )
        
#         # Check daily limit
#         if daily_record.count + increment > mantra.daily_limit:
#             remaining = mantra.daily_limit - daily_record.count
#             return JsonResponse({
#                 'status': 'warning',
#                 'message': f'Daily limit reached! You can only chant {remaining} more times today.',
#                 'daily_limit_reached': True,
#                 'remaining_today': remaining
#             })
        
#         # Update daily record
#         daily_record.count += increment
#         if daily_record.count >= mantra.daily_limit:
#             daily_record.is_completed = True
#             daily_record.completed_at = datetime.now()
            
#             # Send congratulatory message
#             return JsonResponse({
#                 'status': 'daily_completed',
#                 'message': '🎉 Om Namah Shivaya! You have completed today\'s japa! Stay blessed. See you tomorrow! 🎉',
#                 'daily_completed': True
#             })
#         daily_record.save()
        
#         # Update total progress
#         progress.total_chanted += increment
        
#         # Check if mantra is fully completed
#         mantra_completed = False
#         if progress.total_chanted >= mantra.total_count_goal:
#             progress.is_completed = True
#             progress.completed_at = datetime.now()
#             mantra_completed = True
            
#             # Check for next mantra
#             next_mantra = Mantra.objects.filter(
#                 GURU=mantra.GURU, 
#                 is_active=True, 
#                 order__gt=mantra.order
#             ).first()
            
#             if not next_mantra:
#                 next_mantra = Mantra.objects.filter(
#                     GURU=mantra.GURU, 
#                     is_active=True, 
#                     id__gt=mantra.id
#                 ).first()
            
#             next_mantra_data = None
#             if next_mantra:
#                 next_mantra_data = {
#                     'id': next_mantra.id,
#                     'title': next_mantra.title,
#                     'mantra_text': next_mantra.mantra_text,
#                     'total_count_goal': next_mantra.total_count_goal,
#                     'daily_limit': next_mantra.daily_limit
#                 }
            
#             progress.save()
            
#             return JsonResponse({
#                 'status': 'mantra_completed',
#                 'message': f'🎊 Congratulations! You have completed "{mantra.title}"! Moving to next mantra... 🎊',
#                 'mantra_completed': True,
#                 'next_mantra': next_mantra_data
#             })
        
#         progress.save()
        
#         # Record session chunk (optional - for analytics)
#         ChantingSession.objects.create(
#             USER=user,
#             MANTRA=mantra,
#             session_count=increment,
#             started_at=datetime.now() if timestamp else datetime.now()
#         )
        
#         return JsonResponse({
#             'status': 'ok',
#             'message': 'Count updated successfully',
#             'current_daily_count': daily_record.count,
#             'total_chanted': progress.total_chanted,
#             'daily_limit': mantra.daily_limit,
#             'total_goal': mantra.total_count_goal,
#             'daily_limit_reached': daily_record.count >= mantra.daily_limit,
#             'mantra_completed': mantra_completed,
#             'remaining_today': mantra.daily_limit - daily_record.count,
#             'remaining_total': mantra.total_count_goal - progress.total_chanted
#         })
#     except Exception as e:
#         return JsonResponse({
#             'status': 'error',
#             'message': str(e)
#         })

# @csrf_exempt
# def get_user_statistics(request):
#     """Get user's chanting statistics"""
#     try:
#         user_id = request.POST.get('user_id')
#         user = Users.objects.get(AUTHUSER_id=user_id)
        
#         # Get last 7 days stats
#         last_7_days = []
#         for i in range(7):
#             day = datetime.now().date() - timedelta(days=i)
#             daily_total = DailyChantingRecord.objects.filter(
#                 USER=user,
#                 date=day
#             ).aggregate(total=models.Sum('count'))['total'] or 0
            
#             last_7_days.append({
#                 'date': day.strftime('%Y-%m-%d'),
#                 'count': daily_total
#             })
        
#         # Get overall statistics
#         total_mantras_completed = UserMantraProgress.objects.filter(
#             USER=user,
#             is_completed=True
#         ).count()
        
#         total_chants_all_time = DailyChantingRecord.objects.filter(
#             USER=user
#         ).aggregate(total=models.Sum('count'))['total'] or 0
        
#         current_streak = 0
#         check_date = datetime.now().date
        
#         ()
#         while True:
#             daily_record = DailyChantingRecord.objects.filter(
#                 USER=user,
#                 date=check_date
#             ).first()
#             if daily_record and daily_record.count > 0:
#                 current_streak += 1
#                 check_date -= timedelta(days=1)
#             else:
#                 break
        
#         return JsonResponse({
#             'status': 'ok',
#             'last_7_days': last_7_days,
#             'total_mantras_completed': total_mantras_completed,
#             'total_chants_all_time': total_chants_all_time,
#             'current_streak': current_streak,
#             'best_streak': current_streak  # You can calculate best streak separately
#         })
#     except Exception as e:
#         return JsonResponse({'status': 'error', 'message': str(e)})


# @csrf_exempt
# def user_view_video(request):
#     gid = request.POST['gid']
#     data = Video.objects.filter(GURU_id=gid)
#     l = []
#     for a in data:
#         l.append({
#             'id': a.id,
#             'title': a.title,
#             'description': a.description,
#             'video': a.video,
#         })
#     print(l)
#     return JsonResponse({'status': 'ok', 'data': l})

# @csrf_exempt
# def send_review_guru(request):
#     gid = request.POST['gid']
#     review = request.POST['review']
#     rating = request.POST['rating']
#     lid = request.POST.get('lid')  
#     print(gid, review, rating, lid)

#     obj = Review()
#     obj.review = review
#     obj.rating = rating
#     obj.date = datetime.now().date()
#     obj.GURU_id = gid
#     obj.USER = Users.objects.get(AUTHUSER_id=lid)
#     obj.save()
#     return JsonResponse({'status': 'ok'})


# @csrf_exempt
# def send_compliant(request):
#     lid = request.POST['lid']
#     complaint = request.POST['complaint']

#     obj = Complaint()
#     obj.complaint = complaint  # Fixed: changed complaints to complaint
#     obj.date = datetime.now().date()
#     obj.USER = Users.objects.get(AUTHUSER_id=lid)
#     obj.reply = 'pending'
#     obj.status = 'pending'
#     obj.save()
#     return JsonResponse({'status': 'ok'})


# @csrf_exempt
# def user_view_reply(request):
#     lid = request.POST['lid']

#     data = Complaint.objects.filter(USER__AUTHUSER_id=lid)
#     l = []
#     for i in data:
#         l.append({
#             'complaint': i.complaint,
#             'date': i.date,
#             'status': i.status,
#             'reply': i.reply,
#         })
#     print(l)
#     return JsonResponse({'status': 'ok', 'data': l})


# @csrf_exempt
# def user_changepassword_post(request):
#     cpass = request.POST['current_pass']
#     npass = request.POST['new_pass']
#     conpass = request.POST['confirm_pass']
#     lid = request.POST['lid']
#     user = User.objects.get(id=lid)
    
#     if user.check_password(cpass):
#         if npass == conpass:
#             user.set_password(conpass)
#             user.save()
#             return JsonResponse({'status': 'ok'})
#         else:
#             return JsonResponse({'status': 'no', 'message': 'New password mismatch'})
#     else:
#         return JsonResponse({'status': 'no', 'message': 'Current password incorrect'})


# @csrf_exempt
# def view_user_feedback(request):
#     lid = request.POST['lid']
#     guru = Guru.objects.get(AUTHUSER_id=lid)
    
#     data = Review.objects.filter(GURU=guru)
#     l = []
#     for i in data:
#         l.append({
#             'user': i.USER.name,
#             'photo': i.USER.photo,
#             'review': i.review,
#             'rating': i.rating,
#             'date': i.date,
#         })
#     return JsonResponse({'status': 'ok', 'data': l})


# @csrf_exempt
# def User_sendchat(request):
#     FROM_id = request.POST['from_id']
#     TOID_id = request.POST['to_id']
#     msg = request.POST['message']

#     c = Chat()
#     c.FROMID_id = FROM_id 
#     c.TOID_id = TOID_id    
#     c.message = msg
#     c.date_time = datetime.now()  
#     c.save()
#     return JsonResponse({'status': "ok"})


# @csrf_exempt
# def User_viewchat(request):
#     fromid = request.POST["from_id"]
#     toid = request.POST["to_id"]
#     print(fromid, toid)

#     res = Chat.objects.filter(Q(FROMID=fromid, TOID=toid) | Q(FROMID=toid, TOID=fromid))
#     l = []

#     for i in res:
#         l.append({
#             "id": i.id, 
#             "msg": i.message, 
#             "from": i.FROMID_id, 
#             "date": i.date_time, 
#             "to": i.TOID_id
#         })

#     return JsonResponse({"status": "ok", 'data': l})


# @csrf_exempt
# def android_forget_password_post(request):
#     email = request.POST.get('email')
#     if not email:
#         return JsonResponse({'status': 'error', 'message': 'Email is required'})

#     try:
#         user = User.objects.get(username=email)

#         # Generate new password
#         new_pass = str(random.randint(10000, 99999))
#         user.set_password(str(new_pass))  # Fixed: use set_password instead of make_password assignment
#         user.save()

#         # Email configuration
#         smtp_server = "smtp.gmail.com"
#         smtp_port = 587
#         sender_email = "quickreach1234@gmail.com"
#         app_password = "uyav oveo zcic wccw"

#         subject = "Your New Password"
#         body = f"Your new password is: {new_pass}"
#         message = MIMEMultipart()
#         message["From"] = sender_email
#         message["To"] = email
#         message["Subject"] = subject
#         message.attach(MIMEText(body, "plain"))

#         server = smtplib.SMTP(smtp_server, smtp_port)
#         server.starttls()
#         server.login(sender_email, app_password)
#         server.send_message(message)
#         server.quit()

#         return JsonResponse({'status': 'ok', 'message': 'Password sent to your email'})

#     except User.DoesNotExist:
#         return JsonResponse({'status': 'error', 'message': 'Email not found'})

#     except Exception as e:
#         return JsonResponse({'status': 'error', 'message': f'Email send error: {str(e)}'})




# ============ AUTHENTICATION APIs ============

@api_view(['POST'])
@permission_classes([AllowAny])
def user_register(request):
    """User registration API"""
    serializer = RegisterSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({
            'status': 'no',
            'message': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    data = serializer.validated_data
    
    # Create user
    user = User.objects.create_user(
        username=data['email'],
        password=data['password']
    )
    user.groups.add(Group.objects.get(name='User'))
    user.save()
    
    # Save photo
    fs = FileSystemStorage()
    filename = datetime.now().strftime('%Y%m%d%H%M%S') + '.jpg'
    fs.save(filename, data['photo'])
    photo_path = fs.url(filename)
    
    # Create user profile
    obj = Users()
    obj.name = data['name']
    obj.email = data['email']
    obj.phone = data['phone_no']
    obj.gender = data['Gender']
    obj.state = data['state']
    obj.place = data['place']
    obj.district = data['District']
    obj.post = data['Post']
    obj.pin = data['PinCode']
    obj.dob = data['DOB']
    obj.photo = photo_path
    obj.birthstar = data['birth_star']
    obj.country = data['country']
    obj.AUTHUSER = user
    obj.save()
    
    # Create token
    token, _ = Token.objects.get_or_create(user=user)
    
    return Response({
        'status': 'ok',
        'token': token.key,
        'user_id': user.id
    })

@api_view(['POST'])
@permission_classes([AllowAny])
def user_login(request):
    """User login API"""
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({
            'status': 'no',
            'message': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    username = serializer.validated_data['Username']
    password = serializer.validated_data['Password']
    
    user = authenticate(username=username, password=password)
    
    if user is None:
        return Response({
            'status': 'no',
            'message': 'Invalid credentials'
        })
    
    if not user.groups.filter(name='User').exists():
        return Response({
            'status': 'no',
            'message': 'Not a user account'
        })
    
    login(request, user)
    token, _ = Token.objects.get_or_create(user=user)
    
    return Response({
        'status': 'ok',
        'token': token.key,
        'user_id': user.id
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def user_logout(request):
    """User logout API"""
    try:
        request.user.auth_token.delete()
    except:
        pass
    return Response({'status': 'ok'})

@api_view(['POST'])
@permission_classes([AllowAny])
def forget_password(request):
    """Forget password API - sends new password to email"""
    serializer = ForgetPasswordSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({
            'status': 'error',
            'message': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    email = serializer.validated_data['email']
    
    try:
        user = User.objects.get(username=email)
        new_pass = str(random.randint(10000, 99999))
        user.set_password(new_pass)
        user.save()
        
        # Send email
        subject = "Your New Password"
        body = f"Your new password is: {new_pass}"
        
        # Use Django's send_mail
        send_mail(
            subject,
            body,
            settings.EMAIL_HOST_USER,
            [email],
            fail_silently=False
        )
        
        return Response({
            'status': 'ok',
            'message': 'Password sent to your email'
        })
        
    except User.DoesNotExist:
        return Response({
            'status': 'error',
            'message': 'Email not found'
        })
    except Exception as e:
        return Response({
            'status': 'error',
            'message': str(e)
        })

# ============ USER PROFILE APIs ============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_user_profile(request):
    """Get user profile"""
    try:
        user = Users.objects.get(AUTHUSER=request.user)
        serializer = UserSerializer(user)
        return Response({
            'status': 'ok',
            'data': serializer.data
        })
    except Users.DoesNotExist:
        return Response({
            'status': 'error',
            'message': 'User not found'
        })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def edit_user_profile(request):
    """Edit user profile"""
    try:
        obj = Users.objects.get(AUTHUSER=request.user)
        
        # Update fields
        obj.name = request.POST.get('name', obj.name)
        obj.email = request.POST.get('email', obj.email)
        obj.phone = request.POST.get('phone_no', obj.phone)
        obj.gender = request.POST.get('Gender', obj.gender)
        obj.state = request.POST.get('state', obj.state)
        obj.place = request.POST.get('place', obj.place)
        obj.district = request.POST.get('District', obj.district)
        obj.post = request.POST.get('Post', obj.post)
        obj.pin = request.POST.get('PinCode', obj.pin)
        obj.dob = request.POST.get('DOB', obj.dob)
        obj.birthstar = request.POST.get('birth_star', obj.birthstar)
        obj.country = request.POST.get('country', obj.country)
        
        if 'photo' in request.FILES:
            photo = request.FILES['photo']
            fs = FileSystemStorage()
            filename = datetime.now().strftime('%Y%m%d%H%M%S') + ".jpg"
            fs.save(filename, photo)
            obj.photo = fs.url(filename)
        
        obj.save()
        
        return Response({'status': 'ok'})
        
    except Users.DoesNotExist:
        return Response({
            'status': 'error',
            'message': 'User not found'
        })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(request):
    """Change user password"""
    serializer = ChangePasswordSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({
            'status': 'no',
            'message': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    data = serializer.validated_data
    
    if not request.user.check_password(data['current_pass']):
        return Response({
            'status': 'no',
            'message': 'Current password incorrect'
        })
    
    request.user.set_password(data['new_pass'])
    request.user.save()
    
    return Response({'status': 'ok'})

# ============ GURU APIs ============

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_gurus(request):
    """List all gurus"""
    gurus = Guru.objects.all()
    serializer = GuruSerializer(gurus, many=True)
    return Response({
        'status': 'ok',
        'data': serializer.data
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_request_to_guru(request):
    """Send request to guru"""
    gid = request.POST.get('gid')
    user = Users.objects.get(AUTHUSER=request.user)
    guru = Guru.objects.get(id=gid)
    
    if Request_for_guru.objects.filter(USER=user, GURU=guru).exists():
        return Response({
            'status': 'error',
            'message': 'Already requested this guru'
        })
    
    obj = Request_for_guru()
    obj.USER = user
    obj.GURU = guru
    obj.req_date = datetime.now().date()
    obj.status = 'pending'
    obj.save()
    
    return Response({'status': 'ok'})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_user_requests(request):
    """Get user's request status"""
    user = Users.objects.get(AUTHUSER=request.user)
    data = Request_for_guru.objects.filter(USER=user)
    serializer = RequestSerializer(data, many=True)
    
    return Response({
        'status': 'ok',
        'data': serializer.data
    })

# ============ MANTRA APIs ============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_mantras(request):
    """Get mantras for a guru"""
    guru_id = request.POST.get('gid')
    guru = Guru.objects.get(id=guru_id)
    user = Users.objects.get(AUTHUSER=request.user)
    
    mantras = Mantra.objects.filter(GURU=guru, is_active=True)
    
    mantra_list = []
    for mantra in mantras:
        progress, _ = UserMantraProgress.objects.get_or_create(
            USER=user,
            MANTRA=mantra,
            defaults={'total_chanted': 0}
        )
        
        mantra_data = MantraSerializer(mantra).data
        mantra_data.update({
            'total_chanted': progress.total_chanted,
            'is_completed': progress.is_completed,
            'progress_percentage': (progress.total_chanted / mantra.total_count_goal * 100) if mantra.total_count_goal > 0 else 0
        })
        mantra_list.append(mantra_data)
    
    # Find active mantra
    active_mantra = None
    for mantra in mantra_list:
        if not mantra['is_completed']:
            active_mantra = mantra
            break
    
    return Response({
        'status': 'ok',
        'data': mantra_list,
        'active_mantra': active_mantra
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_japa_status(request):
    """Get current japa status"""
    mantra_id = request.POST.get('mantra_id')
    user = Users.objects.get(AUTHUSER=request.user)
    mantra = Mantra.objects.get(id=mantra_id)
    
    progress, _ = UserMantraProgress.objects.get_or_create(
        USER=user,
        MANTRA=mantra,
        defaults={'total_chanted': 0}
    )
    
    today = datetime.now().date()
    daily_record, _ = DailyChantingRecord.objects.get_or_create(
        USER=user,
        MANTRA=mantra,
        date=today,
        defaults={'count': 0}
    )
    
    return Response({
        'status': 'ok',
        'daily_limit': mantra.daily_limit,
        'total_goal': mantra.total_count_goal,
        'current_count': daily_record.count,
        'total_chanted': progress.total_chanted,
        'mantra_name': mantra.title,
        'mantra_text': mantra.mantra_text,
        'daily_limit_reached': daily_record.count >= mantra.daily_limit,
        'mantra_completed': progress.is_completed,
        'progress_percentage': (progress.total_chanted / mantra.total_count_goal * 100) if mantra.total_count_goal > 0 else 0
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_japa_count(request):
    """Update japa count"""
    mantra_id = request.POST.get('mantra_id')
    increment = int(request.POST.get('increment', 1))
    
    user = Users.objects.get(AUTHUSER=request.user)
    mantra = Mantra.objects.get(id=mantra_id)
    today = datetime.now().date()
    
    progress, _ = UserMantraProgress.objects.get_or_create(
        USER=user,
        MANTRA=mantra,
        defaults={'total_chanted': 0}
    )
    
    if progress.is_completed:
        return Response({
            'status': 'error',
            'message': 'Mantra already completed!',
            'mantra_completed': True
        })
    
    daily_record, _ = DailyChantingRecord.objects.get_or_create(
        USER=user,
        MANTRA=mantra,
        date=today,
        defaults={'count': 0}
    )
    
    if daily_record.count + increment > mantra.daily_limit:
        remaining = mantra.daily_limit - daily_record.count
        return Response({
            'status': 'warning',
            'message': f'Daily limit reached! Only {remaining} more times today.',
            'daily_limit_reached': True,
            'remaining_today': remaining
        })
    
    daily_record.count += increment
    if daily_record.count >= mantra.daily_limit:
        daily_record.is_completed = True
        daily_record.completed_at = datetime.now()
    daily_record.save()
    
    progress.total_chanted += increment
    
    if progress.total_chanted >= mantra.total_count_goal:
        progress.is_completed = True
        progress.completed_at = datetime.now()
        progress.save()
        
        # Find next mantra
        next_mantra = Mantra.objects.filter(
            GURU=mantra.GURU,
            is_active=True,
            order__gt=mantra.order
        ).first()
        
        next_data = None
        if next_mantra:
            next_data = {
                'id': next_mantra.id,
                'title': next_mantra.title,
                'mantra_text': next_mantra.mantra_text,
                'total_count_goal': next_mantra.total_count_goal,
                'daily_limit': next_mantra.daily_limit
            }
        
        return Response({
            'status': 'mantra_completed',
            'message': f'🎊 Completed "{mantra.title}"!',
            'mantra_completed': True,
            'next_mantra': next_data
        })
    
    progress.save()
    
    return Response({
        'status': 'ok',
        'current_daily_count': daily_record.count,
        'total_chanted': progress.total_chanted,
        'daily_limit': mantra.daily_limit,
        'total_goal': mantra.total_count_goal,
        'remaining_today': mantra.daily_limit - daily_record.count,
        'remaining_total': mantra.total_count_goal - progress.total_chanted
    })

# ============ VIDEO APIs ============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_guru_videos(request):
    """Get videos from a guru"""
    guru_id = request.POST.get('gid')
    videos = Video.objects.filter(GURU_id=guru_id)
    serializer = VideoSerializer(videos, many=True)
    return Response({
        'status': 'ok',
        'data': serializer.data
    })

# ============ REVIEW APIs ============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def review_guru(request):
    """Submit review for guru"""
    guru_id = request.POST.get('gid')
    review_text = request.POST.get('review')
    rating = request.POST.get('rating')
    
    user = Users.objects.get(AUTHUSER=request.user)
    
    obj = Review()
    obj.review = review_text
    obj.rating = rating
    obj.date = datetime.now().date()
    obj.GURU_id = guru_id
    obj.USER = user
    obj.save()
    
    return Response({'status': 'ok'})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_guru_reviews(request):
    """Get reviews for a guru"""
    guru_id = request.POST.get('gid')
    guru = Guru.objects.get(id=guru_id)
    reviews = Review.objects.filter(GURU=guru)
    serializer = ReviewSerializer(reviews, many=True)
    return Response({
        'status': 'ok',
        'data': serializer.data
    })

# ============ COMPLAINT APIs ============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_complaint(request):
    """Submit a complaint"""
    complaint_text = request.POST.get('complaint')
    user = Users.objects.get(AUTHUSER=request.user)
    
    obj = Complaint()
    obj.complaint = complaint_text
    obj.date = datetime.now().date()
    obj.USER = user
    obj.reply = 'pending'
    obj.status = 'pending'
    obj.save()
    
    return Response({'status': 'ok'})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_complaints(request):
    """Get user's complaints and replies"""
    user = Users.objects.get(AUTHUSER=request.user)
    complaints = Complaint.objects.filter(USER=user)
    serializer = ComplaintSerializer(complaints, many=True)
    return Response({
        'status': 'ok',
        'data': serializer.data
    })

# ============ STATISTICS APIs ============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_user_statistics(request):
    """Get user statistics"""
    user = Users.objects.get(AUTHUSER=request.user)
    
    # Last 7 days
    last_7_days = []
    for i in range(7):
        day = datetime.now().date() - timedelta(days=i)
        daily_total = DailyChantingRecord.objects.filter(
            USER=user,
            date=day
        ).aggregate(total=Sum('count'))['total'] or 0
        
        last_7_days.append({
            'date': day.strftime('%Y-%m-%d'),
            'count': daily_total
        })
    
    # Overall stats
    total_mantras_completed = UserMantraProgress.objects.filter(
        USER=user,
        is_completed=True
    ).count()
    
    total_chants = DailyChantingRecord.objects.filter(
        USER=user
    ).aggregate(total=Sum('count'))['total'] or 0
    
    # Current streak
    current_streak = 0
    check_date = datetime.now().date()
    while True:
        daily_record = DailyChantingRecord.objects.filter(
            USER=user,
            date=check_date
        ).first()
        if daily_record and daily_record.count > 0:
            current_streak += 1
            check_date -= timedelta(days=1)
        else:
            break
    
    return Response({
        'status': 'ok',
        'last_7_days': last_7_days,
        'total_mantras_completed': total_mantras_completed,
        'total_chants_all_time': total_chants,
        'current_streak': current_streak
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_dashboard_count(request):
    """Get dashboard counts"""
    gurus = Guru.objects.all().count()
    mantras = Mantra.objects.all().count()
    videos = Video.objects.all().count()
    
    return Response({
        'status': 'ok',
        'guru': gurus,
        'mantra': mantras,
        'video': videos
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_today_count(request):
    """Get today's chanting count"""
    user = Users.objects.get(AUTHUSER=request.user)
    today = datetime.now().date()
    
    total_count = DailyChantingRecord.objects.filter(
        USER=user,
        date=today
    ).aggregate(total=Sum('count'))['total'] or 0
    
    return Response({
        'status': 'ok',
        'today_count': total_count
    })

# ============ CHAT APIs ============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_chat(request):
    """Send chat message"""
    to_id = request.POST.get('to_id')
    message = request.POST.get('message')
    
    chat = Chat()
    chat.FROMID = request.user
    chat.TOID_id = to_id
    chat.message = message
    chat.date_time = datetime.now()
    chat.save()
    
    return Response({'status': 'ok'})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_chat(request):
    """Get chat history"""
    to_id = request.POST.get('to_id')
    
    chat_messages = Chat.objects.filter(
        Q(FROMID=request.user, TOID_id=to_id) |
        Q(FROMID_id=to_id, TOID=request.user)
    ).order_by('date_time')
    
    messages = []
    for msg in chat_messages:
        messages.append({
            'id': msg.id,
            'message': msg.message,
            'from': msg.FROMID_id,
            'to': msg.TOID_id,
            'date': msg.date_time
        })
    
    return Response({
        'status': 'ok',
        'data': messages
    })

# ============ GURU-SPECIFIC APIs (for guru mobile view) ============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_guru_requests(request):
    """Guru views pending requests"""
    if not request.user.groups.filter(name='Guru').exists():
        return Response({
            'status': 'error',
            'message': 'Not a guru account'
        })
    
    guru = Guru.objects.get(AUTHUSER=request.user)
    requests = Request_for_guru.objects.filter(GURU=guru, status='pending')
    serializer = RequestSerializer(requests, many=True)
    
    return Response({
        'status': 'ok',
        'data': serializer.data
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def approve_request(request, request_id):
    """Guru approves a request"""
    if not request.user.groups.filter(name='Guru').exists():
        return Response({
            'status': 'error',
            'message': 'Not a guru account'
        })
    
    try:
        req = Request_for_guru.objects.get(id=request_id)
        req.status = 'approved'
        req.apr_date = datetime.now().date()
        req.save()
        return Response({'status': 'ok'})
    except Request_for_guru.DoesNotExist:
        return Response({
            'status': 'error',
            'message': 'Request not found'
        })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reject_request(request, request_id):
    """Guru rejects a request"""
    if not request.user.groups.filter(name='Guru').exists():
        return Response({
            'status': 'error',
            'message': 'Not a guru account'
        })
    
    try:
        req = Request_for_guru.objects.get(id=request_id)
        req.status = 'rejected'
        req.apr_date = datetime.now().date()
        req.save()
        return Response({'status': 'ok'})
    except Request_for_guru.DoesNotExist:
        return Response({
            'status': 'error',
            'message': 'Request not found'
        })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_approved_users(request):
    """Guru views approved users"""
    if not request.user.groups.filter(name='Guru').exists():
        return Response({
            'status': 'error',
            'message': 'Not a guru account'
        })
    
    guru = Guru.objects.get(AUTHUSER=request.user)
    approved = Request_for_guru.objects.filter(GURU=guru, status='approved')
    serializer = RequestSerializer(approved, many=True)
    
    return Response({
        'status': 'ok',
        'data': serializer.data
    })