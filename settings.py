import os

DEBUG = os.environ['SERVER_SOFTWARE'].startswith('Dev')
ADMIN_EMAIL = 'sdidit@gmail.com'
ROOT = os.path.dirname(__file__)
STATIC_ROOT = os.path.join(ROOT, 'static')
TEMPLATE_ROOT = os.path.join(ROOT, 'templates')
CURRENT_VERSION_ID = os.environ['CURRENT_VERSION_ID']
DEFAULT_CHARSET = 'iso-8859-1'

def template_path(tmpl):
    return os.path.join(TEMPLATE_ROOT, tmpl)

def admin_template_path(tmpl):
    return os.path.join(TEMPLATE_ROOT, 'admin', tmpl)

def shell_template_path(tmpl):
    return os.path.join(TEMPLATE_ROOT, 'shell', tmpl)

def manager_template_path(tmpl):
    return os.path.join(TEMPLATE_ROOT, 'manager', tmpl)

