from django.shortcuts import render
from django.views.generic.base import TemplateView
from .models import Post

class HomepageView(TemplateView):
    template_name='homepage.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['important_posts'] = Post.objects.filter(important=True)[:10]
        context['latest_posts'] = Post.objects.all()[:10]
        return context
