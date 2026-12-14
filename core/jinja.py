from jinja2 import Environment, pass_context
from django.templatetags.static import static
from django.contrib.messages import get_messages
from django.urls import reverse
@pass_context
def url_for(ctx, endpoint, **kwargs):
 names={'static':'static'}
 try:
  if endpoint=='static': return static(kwargs.get('filename',''))
  return reverse(endpoint, kwargs=kwargs or None)
 except Exception:
  return '/'
@pass_context
def get_flashed_messages(ctx, with_categories=False):
 req=ctx.get('request')
 if not req: return []
 msgs=list(get_messages(req))
 return [(m.tags or 'info',str(m)) for m in msgs] if with_categories else [str(m) for m in msgs]
def environment(**options):
 env=Environment(**options); env.globals.update(url_for=url_for,get_flashed_messages=get_flashed_messages); return env
