from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from core.models import User
class Command(BaseCommand):
 help='Create a QuickMechanic role-based admin user'
 def add_arguments(self,parser):
  parser.add_argument('--name',default='Administrator');parser.add_argument('--mobile',required=True);parser.add_argument('--password',required=True)
 def handle(self,*args,**opts):
  user,created=User.objects.update_or_create(mobile=opts['mobile'],defaults={'name':opts['name'],'password_hash':make_password(opts['password']),'role':'admin','verified':True,'active':True})
  self.stdout.write(self.style.SUCCESS(('Created' if created else 'Updated')+' QuickMechanic admin: '+user.mobile))
