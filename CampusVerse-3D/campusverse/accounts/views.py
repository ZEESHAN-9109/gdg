from django.contrib import messages
from django.contrib.auth import get_user_model, login, update_session_auth_hash
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.views import LoginView
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from campus.utils import paginate

from .forms import LoginForm, ProfileForm, RegisterForm, RoleForm, StyledPasswordChangeForm, UserForm
from .models import Profile

User = get_user_model()


class CampusLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f"Welcome back, {form.get_user().first_name or form.get_user().username}! Systems online.")
        return super().form_valid(form)


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, "Your CampusVerse ID is active. Welcome aboard!")
        return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})


@login_required
def profile(request):
    user = request.user
    profile_obj, _ = Profile.objects.get_or_create(user=user)
    user_form = UserForm(instance=user)
    profile_form = ProfileForm(instance=profile_obj)
    password_form = StyledPasswordChangeForm(user)
    if request.method == "POST":
        if request.POST.get("action") == "password":
            password_form = StyledPasswordChangeForm(user, request.POST)
            if password_form.is_valid():
                password_form.save()
                update_session_auth_hash(request, password_form.user)
                messages.success(request, "Password updated.")
                return redirect("accounts:profile")
            messages.error(request, "Please fix the password errors below.")
        else:
            user_form = UserForm(request.POST, instance=user)
            profile_form = ProfileForm(request.POST, instance=profile_obj)
            if user_form.is_valid() and profile_form.is_valid():
                user_form.save()
                profile_form.save()
                messages.success(request, "Profile & settings saved.")
                return redirect("accounts:profile")
            messages.error(request, "Please fix the highlighted fields.")
    stats = {
        "classes": user.enrolled_sessions.count(),
        "events": user.event_registrations.count(),
        "reports": user.item_reports.count(),
        "claims": user.item_claims.count(),
    }
    return render(request, "accounts/profile.html", {
        "user_form": user_form, "profile_form": profile_form, "password_form": password_form, "stats": stats,
    })


@permission_required("accounts.manage_users", raise_exception=True)
def users_manage(request):
    qs = User.objects.select_related("profile").order_by("profile__role", "first_name", "username")
    q = request.GET.get("q", "").strip()
    role = request.GET.get("role", "")
    if q:
        qs = qs.filter(Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q))
    if role in Profile.Role.values:
        qs = qs.filter(profile__role=role)
    page, qstring = paginate(request, qs, 12)
    counts = {r: Profile.objects.filter(role=r).count() for r in Profile.Role.values}
    return render(request, "accounts/users_manage.html", {
        "page": page, "qstring": qstring, "q": q, "role": role, "roles": Profile.Role.choices, "counts": counts,
    })


@require_POST
@permission_required("accounts.manage_users", raise_exception=True)
def user_update(request, pk):
    target = get_object_or_404(User, pk=pk)
    if target == request.user:
        messages.error(request, "You cannot change your own role or status.")
        return redirect("accounts:users")
    action = request.POST.get("action")
    if action == "role":
        form = RoleForm(request.POST)
        if form.is_valid():
            prof, _ = Profile.objects.get_or_create(user=target)
            prof.role = form.cleaned_data["role"]
            prof.save()
            messages.success(request, f"{target.username} is now {prof.get_role_display()}.")
        else:
            messages.error(request, "Invalid role.")
    elif action == "toggle":
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        messages.success(request, f"{target.username} {'activated' if target.is_active else 'deactivated'}.")
    return redirect(request.POST.get("next") or "accounts:users")
