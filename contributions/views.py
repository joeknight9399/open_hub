from django.shortcuts import render

def list_contributions(request):
    return render(request, "contributions/list.html")
