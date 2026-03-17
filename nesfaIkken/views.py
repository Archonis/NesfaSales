from django.shortcuts import render
from base.models import AmazonAdc
from nesfaIkken.load_adcs import load_adcs


def homepage(request):
    return render(request, 'home.html')


def loadtest(request):
    load_adcs()
    return AmazonAdc.objects.count()
