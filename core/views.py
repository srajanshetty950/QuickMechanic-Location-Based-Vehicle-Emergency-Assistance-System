import json, random
from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse, HttpResponseForbidden
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.contrib.auth.hashers import make_password, check_password
from .models import User, Mechanic, Vehicle, MaintenanceReminder, ServiceRequest, Message, Location, Rating, Notification, OTP


def current_user(request):
 uid=request.session.get('user_id')
 return User.objects.filter(id=uid).first() if uid else None


def render_page(request, template, **ctx):
 ctx.setdefault('user',current_user(request))
 return render(request,template,ctx,using='jinja2')


def dashboard_for(user):
 return {'customer':'customer_dashboard','mechanic':'mechanic_dashboard','admin':'admin_dashboard'}[user.role]


def require_role(request, role=None):
 u=current_user(request)
 if not u or not u.active:
  messages.warning(request,'Please log in first.')
  return None
 if role and u.role!=role:
  messages.error(request,'You do not have permission to open that page.')
  return None
 return u


def create_otp(mobile, purpose):
 code=f'{random.randint(0,999999):06d}'
 OTP.objects.create(mobile=mobile,code=code,purpose=purpose,expires_at=timezone.now()+timedelta(minutes=5))
 return code


def notify(recipient, title, body='', sr=None):
 if recipient:
  Notification.objects.create(recipient=recipient,title=title,body=body,request=sr)


def notify_mechanics(title, body='', sr=None):
 for mechanic in Mechanic.objects.select_related('user').filter(approved=True,available=True,user__active=True):
  notify(mechanic.user,title,body,sr)


def index(request):
 return render_page(request,'index.html')


def login_view(request,role):
 if role not in ('customer','mechanic','admin'): return redirect('index')
 if request.method=='POST':
  mobile=request.POST.get('mobile','').strip()
  password=request.POST.get('password','')
  user=User.objects.filter(mobile=mobile,role=role).first()
  if user and user.active and check_password(password,user.password_hash):
   mechanic=Mechanic.objects.filter(user=user).first()
   if role=='mechanic' and (not mechanic or not mechanic.approved):
    messages.warning(request,'Your mechanic account is waiting for admin approval.')
    return redirect('login',role='mechanic')
   request.session.flush()
   request.session['user_id']=user.id
   return redirect(dashboard_for(user))
  messages.error(request,'Invalid mobile number or password.')
 return render_page(request,'login.html',role=role)


def forgot_password(request):
 if request.method=='POST':
  mobile=request.POST.get('mobile','').strip()
  user=User.objects.filter(mobile=mobile,active=True).first()
  if not user:
   messages.error(request,'No active account was found with that mobile number.')
   return redirect('forgot_password')
  code=create_otp(mobile,'reset')
  messages.info(request,f'Demo reset OTP: {code} — connect an SMS provider for real messages.')
  return redirect(f'/reset-password/verify?mobile={mobile}')
 return render_page(request,'forgot_password.html')


def verify_reset_otp(request):
 mobile=request.GET.get('mobile') or request.POST.get('mobile','')
 if request.method=='POST':
  otp=OTP.objects.filter(mobile=mobile,purpose='reset').order_by('-id').first()
  if otp and otp.expires_at>=timezone.now() and otp.code==request.POST.get('otp'):
   request.session['reset_mobile']=mobile
   messages.success(request,'OTP verified. Set your new password.')
   return redirect('reset_password')
  messages.error(request,'Invalid or expired OTP.')
 return render_page(request,'reset_otp.html',mobile=mobile)


def reset_password(request):
 mobile=request.session.get('reset_mobile')
 if not mobile:
  messages.warning(request,'Verify your reset OTP first.')
  return redirect('forgot_password')
 if request.method=='POST':
  password=request.POST.get('password','')
  confirm=request.POST.get('confirm_password','')
  if len(password)<6:
   messages.error(request,'Password must contain at least 6 characters.')
  elif password!=confirm:
   messages.error(request,'Passwords do not match.')
  else:
   User.objects.filter(mobile=mobile).update(password_hash=make_password(password),verified=True)
   request.session.pop('reset_mobile',None)
   OTP.objects.filter(mobile=mobile,purpose='reset').delete()
   messages.success(request,'Password changed successfully. Please sign in.')
   user=User.objects.filter(mobile=mobile).first()
   return redirect('login',role=user.role if user else 'customer')
 return render_page(request,'reset_password.html',mobile=mobile)


def register(request,role):
 if role not in ('customer','mechanic'): return redirect('index')
 if request.method=='POST':
  mobile=request.POST.get('mobile','').strip()
  password=request.POST.get('password','')
  confirm_password=request.POST.get('confirm_password','')
  if User.objects.filter(mobile=mobile).exists():
   messages.error(request,'That mobile number is already registered.')
   return redirect('register',role=role)
  if len(password)<6:
   messages.error(request,'Password must contain at least 6 characters.')
   return redirect('register',role=role)
  if password!=confirm_password:
   messages.error(request,'Passwords do not match.')
   return redirect('register',role=role)
  user=User.objects.create(name=request.POST.get('name','').strip(),mobile=mobile,email=request.POST.get('email','').strip(),password_hash=make_password(password),role=role,verified=True)
  if role=='mechanic':
   Mechanic.objects.create(user=user,specialization=request.POST.get('specialization') or 'General',experience=int(request.POST.get('experience') or 0),service_area=request.POST.get('service_area',''))
  messages.success(request,'Account created. You can now sign in.')
  return redirect('login',role=role)
 return render_page(request,'register.html',role=role)


def verify_otp(request):
 mobile=request.GET.get('mobile') or request.POST.get('mobile','')
 if request.method=='POST':
  otp=OTP.objects.filter(mobile=mobile,purpose='register').order_by('-id').first()
  if otp and otp.expires_at>=timezone.now() and otp.code==request.POST.get('otp'):
   user=User.objects.filter(mobile=mobile).first()
   user.verified=True
   user.save()
   messages.success(request,'Mobile number verified successfully.')
   return redirect('login',role=user.role)
  messages.error(request,'Invalid or expired OTP.')
 return render_page(request,'otp.html',mobile=mobile)


def logout_view(request):
 request.session.flush()
 return redirect('index')


def customer_dashboard(request):
 u=require_role(request,'customer')
 if not u:return redirect('login',role='customer')
 return render_page(request,'customer/dashboard.html',user=u,requests=ServiceRequest.objects.filter(customer=u).order_by('-id'),reminders=MaintenanceReminder.objects.filter(customer=u).order_by('due_date'),today=timezone.localdate())


@require_POST
def add_reminder(request):
 u=require_role(request,'customer')
 if not u:return redirect('login',role='customer')
 vehicle=Vehicle.objects.filter(id=request.POST.get('vehicle_id'),customer=u).first()
 title=request.POST.get('title','').strip()
 try:
  from datetime import date
  due=date.fromisoformat(request.POST.get('due_date',''))
 except ValueError:
  due=None
 if not vehicle or not title or not due: messages.error(request,'Choose a vehicle, reminder title and valid due date.')
 else:
  MaintenanceReminder.objects.create(customer=u,vehicle=vehicle,title=title,due_date=due,notes=request.POST.get('notes','').strip())
  messages.success(request,'Maintenance reminder added.')
 return redirect('/customer#maintenance')


@require_POST
def complete_reminder(request,reminder_id):
 u=require_role(request,'customer')
 if not u:return redirect('login',role='customer')
 r=get_object_or_404(MaintenanceReminder,id=reminder_id,customer=u)
 r.completed=not r.completed
 r.save()
 messages.success(request,'Reminder updated.')
 return redirect('/customer#maintenance')


def diagnostics(request):
 u=require_role(request,'customer')
 if not u:return redirect('login',role='customer')
 symptoms={'engine_wont_start':('Engine will not start','Check whether the battery terminals are secure and the lights work. A weak battery or starter issue is possible.','Battery / starter inspection'),'overheating':('Engine overheating','Pull over safely, switch off the engine and let it cool. Never open a hot radiator cap. Low coolant or a cooling-system fault may be involved.','Cooling-system inspection'),'flat_tyre':('Flat tyre','Move to a safe, level place away from traffic. Use a spare only if safe; otherwise request roadside assistance.','Tyre repair or replacement'),'battery_weak':('Weak battery / dim lights','A discharged or ageing battery or charging-system problem may cause these symptoms.','Battery and alternator test'),'brake_noise':('Brake noise','Avoid unnecessary driving if braking feels weak or grinding is loud. Have the brakes inspected promptly.','Brake inspection'),'low_mileage':('Low fuel efficiency','Tyre pressure, air filters, driving conditions and scheduled servicing can affect mileage.','Routine vehicle inspection'),'other':('Other issue','Describe the symptoms to a qualified mechanic. This helper cannot confirm a fault remotely.','Professional diagnosis')}
 advice=symptoms.get(request.POST.get('symptom'),symptoms['other']) if request.method=='POST' else None
 return render_page(request,'diagnostics.html',advice=advice)


@require_POST
def add_vehicle(request):
 u=require_role(request,'customer')
 if not u:return redirect('login',role='customer')
 Vehicle.objects.create(customer=u,number=request.POST.get('number','').strip().upper(),model=request.POST.get('model','').strip(),vehicle_type=request.POST.get('vehicle_type') or 'Car')
 messages.success(request,'Vehicle added to your garage.')
 return redirect('customer_dashboard')


@require_POST
def create_request(request):
 u=require_role(request,'customer')
 if not u:return redirect('login',role='customer')
 vehicle=Vehicle.objects.filter(id=request.POST.get('vehicle_id'),customer=u).first()
 try:
  lat=float(request.POST.get('lat'))
  lng=float(request.POST.get('lng'))
 except (TypeError,ValueError):
  lat,lng=12.9716,77.5946
 if not vehicle:
  messages.error(request,'Please select one of your vehicles.')
  return redirect('customer_dashboard')
 sr=ServiceRequest.objects.create(customer=u,vehicle=vehicle,issue=request.POST.get('issue','Other'),description=request.POST.get('description',''),lat=lat,lng=lng)
 notify(u,'Request created',f'Your {sr.issue} request is waiting for an available mechanic.',sr)
 notify_mechanics('New nearby request',f'{u.name} needs help with {sr.issue}.',sr)
 messages.success(request,'Emergency request sent to available mechanics.')
 return redirect('track',request_id=sr.id)


def mechanic_dashboard(request):
 u=require_role(request,'mechanic')
 if not u:return redirect('login',role='mechanic')
 mechanic=Mechanic.objects.filter(user=u).first()
 reqs=ServiceRequest.objects.filter(mechanic=mechanic) | ServiceRequest.objects.filter(mechanic__isnull=True)
 ratings=Rating.objects.filter(mechanic=mechanic)
 avg_rating=round(sum(r.stars for r in ratings)/ratings.count(),1) if ratings.exists() else None
 return render_page(request,'mechanic/dashboard.html',user=u,mechanic=mechanic,requests=reqs.order_by('-id'),ratings=ratings.order_by('-id')[:5],avg_rating=avg_rating)


@require_POST
def mechanic_availability(request):
 u=require_role(request,'mechanic')
 if not u:return redirect('login',role='mechanic')
 m=get_object_or_404(Mechanic,user=u)
 m.available=request.POST.get('available')=='1'
 m.save()
 messages.success(request,'Availability updated.')
 return redirect('mechanic_dashboard')


@require_POST
def accept_request(request,request_id):
 u=require_role(request,'mechanic')
 if not u:return redirect('login',role='mechanic')
 m=get_object_or_404(Mechanic,user=u)
 sr=get_object_or_404(ServiceRequest,id=request_id)
 if sr.mechanic_id and sr.mechanic_id!=m.id:return HttpResponseForbidden('Forbidden')
 sr.mechanic=m
 sr.status='ACCEPTED'
 sr.save()
 m.available=False
 m.save()
 notify(sr.customer,'Mechanic assigned',f'{u.name} accepted your request and can now chat with you.',sr)
 messages.success(request,'Request accepted. Start sharing live location when you are on the way.')
 return redirect('track',request_id=sr.id)


@require_POST
def update_status(request,request_id):
 u=require_role(request,'mechanic')
 if not u:return redirect('login',role='mechanic')
 m=get_object_or_404(Mechanic,user=u)
 sr=get_object_or_404(ServiceRequest,id=request_id)
 if sr.mechanic_id!=m.id:return HttpResponseForbidden('Forbidden')
 old_status=sr.status
 status=request.POST.get('status','ON_THE_WAY')
 allowed={'ON_THE_WAY','ARRIVED','SERVICE_STARTED','COMPLETED','CANCELLED'}
 if status not in allowed:return HttpResponse('Invalid status',status=400)
 sr.status=status
 estimate_raw=request.POST.get('estimated_cost','').strip()
 final_raw=request.POST.get('final_cost','').strip()
 if estimate_raw:
  try:
   sr.estimated_cost=float(estimate_raw)
   sr.estimate_notes=request.POST.get('estimate_notes','').strip()
   sr.estimate_status='PENDING'
   notify(sr.customer,'Estimate ready',f'{u.name} sent a repair estimate for approval.',sr)
  except ValueError:
   messages.error(request,'Estimate amount must be a number.')
 if final_raw:
  try:
   sr.final_cost=float(final_raw)
   sr.invoice_notes=request.POST.get('invoice_notes','').strip()
   sr.invoice_status='PENDING'
   notify(sr.customer,'Invoice ready',f'{u.name} sent a final invoice for approval.',sr)
  except ValueError:
   messages.error(request,'Final invoice amount must be a number.')
 sr.save()
 if status!=old_status:
  notify(sr.customer,'Booking status updated',f'Your request is now {status.replace("_"," ").title()}.',sr)
 if status in ('COMPLETED','CANCELLED'):
  m.available=True
  m.save()
 messages.success(request,'Service updated.')
 return redirect('track',request_id=sr.id)


@require_POST
def customer_decision(request,request_id,kind,decision):
 u=require_role(request,'customer')
 if not u:return redirect('login',role='customer')
 sr=get_object_or_404(ServiceRequest,id=request_id,customer=u)
 if not sr.mechanic:return redirect('track',request_id=sr.id)
 if kind=='estimate' and sr.estimate_status=='PENDING':
  sr.estimate_status='APPROVED' if decision=='approve' else 'REJECTED'
  sr.save()
  notify(sr.mechanic.user,'Estimate response',f'{u.name} {sr.estimate_status.lower()} the repair estimate.',sr)
  messages.success(request,'Estimate response sent.')
 elif kind=='invoice' and sr.invoice_status=='PENDING':
  sr.invoice_status='APPROVED' if decision=='approve' else 'REJECTED'
  sr.save()
  notify(sr.mechanic.user,'Invoice response',f'{u.name} {sr.invoice_status.lower()} the final invoice.',sr)
  messages.success(request,'Invoice response sent.')
 else:
  messages.info(request,'There is no pending approval for that item.')
 return redirect('track',request_id=sr.id)


@require_POST
def mechanic_location(request):
 u=require_role(request,'mechanic')
 if not u:return JsonResponse({'ok':False},status=403)
 try:
  data=json.loads(request.body)
  sr=get_object_or_404(ServiceRequest,id=int(data['request_id']))
  m=get_object_or_404(Mechanic,user=u)
  lat=float(data['lat'])
  lng=float(data['lng'])
 except Exception:
  return JsonResponse({'ok':False},status=400)
 if sr.mechanic_id!=m.id:return JsonResponse({'ok':False},status=403)
 m.lat=lat
 m.lng=lng
 m.save()
 Location.objects.create(request=sr,mechanic=m,lat=lat,lng=lng)
 return JsonResponse({'ok':True})


def can_access(sr,u):
 return (u.role=='admin') or (u.role=='customer' and sr.customer_id==u.id) or (u.role=='mechanic' and sr.mechanic and sr.mechanic.user_id==u.id)


def track(request,request_id):
 u=require_role(request)
 if not u:return redirect('index')
 sr=get_object_or_404(ServiceRequest,id=request_id)
 if not can_access(sr,u):return HttpResponseForbidden('Forbidden')
 return render_page(request,'track.html',sr=sr,user=u,latest_location=sr.locations.order_by('-id').first())


def chat(request,request_id):
 u=require_role(request)
 if not u:return redirect('index')
 sr=get_object_or_404(ServiceRequest,id=request_id)
 if not can_access(sr,u):return HttpResponseForbidden('Forbidden')
 return render_page(request,'chat.html',sr=sr,user=u,messages=sr.messages.select_related('sender').order_by('id'))


def chat_api(request,request_id):
 u=require_role(request)
 if not u:return JsonResponse({'error':'unauthorized'},status=401)
 sr=get_object_or_404(ServiceRequest,id=request_id)
 if not can_access(sr,u):return JsonResponse({'error':'forbidden'},status=403)
 if request.method=='POST':
  try: body=json.loads(request.body).get('body','').strip()
  except Exception: body=''
  if body:
   Message.objects.create(request=sr,sender=u,body=body[:4000])
   if u.role=='customer' and sr.mechanic:
    notify(sr.mechanic.user,'New chat message',f'{u.name}: {body[:80]}',sr)
   elif u.role=='mechanic':
    notify(sr.customer,'New chat message',f'{u.name}: {body[:80]}',sr)
 data=[{'id':m.id,'sender':m.sender.name,'sender_id':m.sender_id,'body':m.body,'time':m.created_at.strftime('%H:%M')} for m in sr.messages.select_related('sender').order_by('id')[:100]]
 return JsonResponse({'messages':data})


def track_api(request,request_id):
 u=require_role(request)
 if not u:return JsonResponse({'error':'unauthorized'},status=401)
 sr=get_object_or_404(ServiceRequest,id=request_id)
 if not can_access(sr,u):return JsonResponse({'error':'forbidden'},status=403)
 loc=sr.locations.filter(mechanic=sr.mechanic).order_by('-id').first() if sr.mechanic_id else None
 lat=loc.lat if loc else (sr.mechanic.lat if sr.mechanic_id else None)
 lng=loc.lng if loc else (sr.mechanic.lng if sr.mechanic_id else None)
 updated_at=loc.created_at if loc else sr.updated_at
 return JsonResponse({'status':sr.status,'estimate_status':sr.estimate_status,'invoice_status':sr.invoice_status,'estimated_cost':sr.estimated_cost,'final_cost':sr.final_cost,'lat':lat,'lng':lng,'updated_at':updated_at.strftime('%H:%M:%S')})


def notifications_api(request):
 u=require_role(request)
 if not u:return JsonResponse({'error':'unauthorized'},status=401)
 qs=u.notifications.select_related('request').order_by('-id')[:15]
 data=[{'id':n.id,'title':n.title,'body':n.body,'read':n.read,'request_id':n.request_id,'time':n.created_at.strftime('%d %b, %I:%M %p')} for n in qs]
 unread=u.notifications.filter(read=False).count()
 return JsonResponse({'notifications':data,'unread':unread})


@require_POST
def mark_notifications_read(request):
 u=require_role(request)
 if not u:return JsonResponse({'error':'unauthorized'},status=401)
 u.notifications.filter(read=False).update(read=True)
 return JsonResponse({'ok':True})


@require_POST
def rate(request,request_id):
 u=require_role(request,'customer')
 if not u:return redirect('login',role='customer')
 sr=get_object_or_404(ServiceRequest,id=request_id)
 if sr.customer_id!=u.id or sr.status!='COMPLETED' or not sr.mechanic:return redirect('customer_dashboard')
 if Rating.objects.filter(request=sr).exists():messages.info(request,'You have already rated this service.')
 else:
  try: stars=max(1,min(5,int(request.POST.get('stars',5))))
  except ValueError:stars=5
  Rating.objects.create(request=sr,customer=u,mechanic=sr.mechanic,stars=stars,review=request.POST.get('review',''))
  notify(sr.mechanic.user,'New review',f'{u.name} rated your service {stars}/5.',sr)
  messages.success(request,'Thanks for your feedback.')
 return redirect('customer_dashboard')


def admin_dashboard(request):
 u=require_role(request,'admin')
 if not u:return redirect('login',role='admin')
 users=User.objects.order_by('-id')
 mechanics=Mechanic.objects.select_related('user').order_by('-id')
 customers=User.objects.filter(role='customer').order_by('-id')
 reqs=ServiceRequest.objects.order_by('-id')
 stats={'users':User.objects.count(),'customers':User.objects.filter(role='customer').count(),'mechanics':Mechanic.objects.count(),'approved_mechanics':Mechanic.objects.filter(approved=True).count(),'pending_mechanics':Mechanic.objects.filter(approved=False).count(),'open_requests':ServiceRequest.objects.exclude(status__in=['COMPLETED','CANCELLED']).count(),'completed':ServiceRequest.objects.filter(status='COMPLETED').count()}
 return render_page(request,'admin/dashboard.html',user=u,users=users,customers=customers,mechanics=mechanics,requests=reqs,stats=stats)


@require_POST
def admin_add_mechanic(request):
 u=require_role(request,'admin')
 if not u:return redirect('login',role='admin')
 mobile=request.POST.get('mobile','').strip()
 if User.objects.filter(mobile=mobile).exists():
  messages.error(request,'A user with that mobile number already exists.')
  return redirect('admin_dashboard')
 pw=request.POST.get('password') or 'Quick@123'
 user=User.objects.create(name=request.POST.get('name','New Mechanic').strip(),mobile=mobile,email=request.POST.get('email','').strip(),password_hash=make_password(pw),role='mechanic',verified=True,active=True)
 Mechanic.objects.create(user=user,specialization=request.POST.get('specialization') or 'General',experience=int(request.POST.get('experience') or 0),service_area=request.POST.get('service_area') or 'Bengaluru',approved=True)
 messages.success(request,f'Mechanic added. Login: {mobile} / {pw}')
 return redirect('admin_dashboard')


@require_POST
def admin_delete_mechanic(request,mechanic_id):
 u=require_role(request,'admin')
 if not u:return redirect('login',role='admin')
 m=get_object_or_404(Mechanic,id=mechanic_id)
 ServiceRequest.objects.filter(mechanic=m).update(mechanic=None)
 Location.objects.filter(mechanic=m).delete()
 Rating.objects.filter(mechanic=m).delete()
 m.user.delete()
 messages.success(request,'Mechanic deleted successfully.')
 return redirect('admin_dashboard')


@require_POST
def approve_mechanic(request,mechanic_id):
 u=require_role(request,'admin')
 if not u:return redirect('login',role='admin')
 m=get_object_or_404(Mechanic,id=mechanic_id)
 m.approved=True
 m.user.verified=True
 m.user.save()
 m.save()
 notify(m.user,'Mechanic account approved','You can now log in and accept service requests.')
 messages.success(request,'Mechanic approved.')
 return redirect('admin_dashboard')


@require_POST
def toggle_user(request,user_id):
 u=require_role(request,'admin')
 if not u:return redirect('login',role='admin')
 target=get_object_or_404(User,id=user_id)
 if target.role!='admin':
  target.active=not target.active
  target.save()
 return redirect('admin_dashboard')
