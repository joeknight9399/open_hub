from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import ChatMessage

@login_required
def chat_room(request):
    messages = ChatMessage.objects.all()
    if request.method == "POST":
        content = request.POST.get("content")
        if content.strip():
            ChatMessage.objects.create(sender=request.user, content=content)
        return redirect("chat:room")
    return render(request, "chat/chat_room.html", {"messages": messages})


from django.shortcuts import get_object_or_404

@login_required
def delete_message(request, msg_id):
    msg = get_object_or_404(ChatMessage, id=msg_id, sender=request.user)
    msg.deleted = True
    msg.save()
    return redirect("chat:room")


@login_required
def edit_message(request, msg_id):
    msg = get_object_or_404(ChatMessage, id=msg_id, sender=request.user)

    if request.method == "POST":
        new_content = request.POST.get("content")
        if new_content:
            msg.content = new_content
            msg.edited = True
            msg.save()
        return redirect("chat:room")

    return render(request, "chat/edit_message.html", {"msg": msg})
