from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from .models import Department, Staff, ppd


def _num(val, conv):
    return None if val in (None, '') else conv(val)


def _context(user):
    if not user.is_authenticated:
        return None, None, {}
    if user.is_superuser:
        role, dept = 'superuser', None
    else:
        staff = getattr(user, 'staff_profile', None)
        role = staff.designation if staff else None
        dept = staff.department if staff else None

    is_global = role in ('principal', 'superuser')
    perms = {
        'role': role,
        'user_dept': dept,
        'is_global': is_global,
        'can_view_students': role in ('student_in_charge', 'hod', 'principal', 'superuser'),
        'can_view_staff': role in ('hod', 'principal', 'superuser'),
        'can_add_department': is_global,
        'can_add_student': role in ('hod', 'principal', 'superuser'),
        'can_update_student': role in ('hod', 'principal', 'superuser'),
        'can_delete_student': is_global,
        'can_add_staff': role in ('hod', 'principal', 'superuser'),
        'can_delete_staff': is_global,
    }
    return role, dept, perms


def _resolve_dept(request, perms, user_dept):
    if perms['is_global']:
        dept_id = request.POST.get('department') or None
        return Department.objects.filter(department_id=dept_id).first() if dept_id else None
    return user_dept


def login_view(request):
    if request.user.is_authenticated:
        return redirect('index')
    if request.method == 'POST':
        email = (request.POST.get('email') or '').strip()
        user = authenticate(request, username=email, password=request.POST.get('password') or '')
        if user:
            login(request, user)
            return redirect('index')
        return render(request, 'login.html', {'error': 'Invalid email or password.', 'email': email}, status=401)
    return render(request, 'login.html')


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def index(request):
    _, user_dept, perms = _context(request.user)
    if not perms['can_view_students']:
        raise PermissionDenied("No role assigned.")

    students = ppd.objects.select_related('department').all()
    staff_members = Staff.objects.select_related('department').all() if perms['can_view_staff'] else Staff.objects.none()
    selected_dept = request.GET.get('department', '').strip()
    selected_section = request.GET.get('section', '').strip()

    if perms['is_global']:
        if selected_dept:
            students = students.filter(department__department_id=selected_dept)
            staff_members = staff_members.filter(department__department_id=selected_dept)
    elif user_dept:
        students = students.filter(department=user_dept)
        staff_members = staff_members.filter(department=user_dept)
        selected_dept = str(user_dept.department_id)
    else:
        students, staff_members = students.none(), staff_members.none()

    section_qs = ppd.objects.all() if perms['is_global'] else (ppd.objects.filter(department=user_dept) if user_dept else ppd.objects.none())
    if perms['is_global'] and selected_dept:
        section_qs = section_qs.filter(department__department_id=selected_dept)
    if selected_section:
        students = students.filter(section__iexact=selected_section)

    sections = section_qs.exclude(section__isnull=True).exclude(section__exact='').values_list('section', flat=True).distinct().order_by('section')
    return render(request, 'index.html', {
        'students': students,
        'staff_members': staff_members,
        'departments': Department.objects.all(),
        'selected_dept': selected_dept,
        'selected_section': selected_section,
        'available_sections': sections,
        **perms,
    })


@login_required
def add_department(request):
    _, _, perms = _context(request.user)
    if not perms['can_add_department']:
        raise PermissionDenied("Not allowed.")

    if request.method == 'POST':
        raw_id = (request.POST.get('department_id') or '').strip()
        name = (request.POST.get('department_name') or '').strip()
        try:
            dept_id = int(raw_id)
        except ValueError:
            return render(request, 'add_department.html', {'error': 'Department number must be an integer.', 'department_id': raw_id, 'department_name': name, **perms}, status=400)

        if not name or Department.objects.filter(department_id=dept_id).exists() or Department.objects.filter(department_name__iexact=name).exists():
            return render(request, 'add_department.html', {'error': 'Valid, unique department number and name required.', 'department_id': raw_id, 'department_name': name, **perms}, status=400)

        Department.objects.create(department_id=dept_id, department_name=name)
        return redirect('index')
    return render(request, 'add_department.html', perms)


@login_required
def add_student(request):
    _, user_dept, perms = _context(request.user)
    if not perms['can_add_student']:
        raise PermissionDenied("Not allowed.")

    depts = Department.objects.all() if perms['is_global'] else Department.objects.filter(pk=getattr(user_dept, 'pk', None))
    if request.method == 'POST':
        name = (request.POST.get('Name') or '').strip()
        try:
            roll = _num(request.POST.get('Roll'), int)
            cgpa = _num(request.POST.get('CGPA'), float)
        except (TypeError, ValueError):
            return render(request, 'insert.html', {'error': 'Roll and CGPA must be valid numbers.', 'data': request.POST, 'departments': depts, **perms}, status=400)
        if not name:
            return render(request, 'insert.html', {'error': 'Name is required.', 'data': request.POST, 'departments': depts, **perms}, status=400)

        ppd.objects.create(
            Name=name,
            Roll=roll,
            section=(request.POST.get('Section') or '').strip() or None,
            cgpa=cgpa,
            mentor=(request.POST.get('Mentor') or '').strip() or None,
            department=_resolve_dept(request, perms, user_dept),
        )
        return redirect('index')
    return render(request, 'insert.html', {'departments': depts, **perms})


@login_required
def update(request, student_id):
    _, user_dept, perms = _context(request.user)
    if not perms['can_update_student']:
        raise PermissionDenied("Not allowed.")

    student = get_object_or_404(ppd, id=student_id)
    if not perms['is_global'] and student.department != user_dept:
        raise PermissionDenied("Department mismatch.")

    depts = Department.objects.all() if perms['is_global'] else Department.objects.filter(pk=getattr(user_dept, 'pk', None))
    if request.method == 'POST':
        name = (request.POST.get('Name') or '').strip()
        try:
            roll = _num(request.POST.get('Roll'), int)
            cgpa = _num(request.POST.get('CGPA'), float)
        except (TypeError, ValueError):
            return render(request, 'update.html', {'student': student, 'departments': depts, 'error': 'Roll and CGPA must be valid numbers.', **perms}, status=400)
        if not name:
            return render(request, 'update.html', {'student': student, 'departments': depts, 'error': 'Name is required.', **perms}, status=400)

        student.Name = name
        student.Roll = roll
        student.section = (request.POST.get('Section') or '').strip() or None
        student.cgpa = cgpa
        student.mentor = (request.POST.get('Mentor') or '').strip() or None
        student.department = _resolve_dept(request, perms, user_dept)
        student.save()
        return redirect('index')
    return render(request, 'update.html', {'student': student, 'departments': depts, **perms})


@login_required
def delete(request, student_id):
    _, _, perms = _context(request.user)
    if not perms['can_delete_student']:
        raise PermissionDenied("Not allowed.")
    get_object_or_404(ppd, id=student_id).delete()
    return redirect('index')


@login_required
def add_staff(request):
    role, user_dept, perms = _context(request.user)
    if not perms['can_add_staff']:
        raise PermissionDenied("Not allowed.")

    depts = Department.objects.all() if perms['is_global'] else Department.objects.filter(pk=getattr(user_dept, 'pk', None))
    allowed_roles = [(Staff.ROLE_INCHARGE, 'Student in charge')] if role == 'hod' else Staff.ROLE_CHOICES

    if request.method == 'POST':
        email = (request.POST.get('email') or '').strip().lower()
        password = request.POST.get('password') or ''
        designation = (request.POST.get('designation') or '').strip()
        ctx = {'email': email, 'selected_designation': designation, 'departments': depts, 'allowed_roles': allowed_roles, **perms}

        if not email or not password or not designation:
            return render(request, 'add_staff.html', {'error': 'All fields are required.', **ctx}, status=400)
        if designation not in [c for c, _ in allowed_roles]:
            return render(request, 'add_staff.html', {'error': 'Invalid designation.', **ctx}, status=403)
        if Staff.objects.filter(email__iexact=email).exists() or User.objects.filter(email__iexact=email).exists():
            return render(request, 'add_staff.html', {'error': 'Email already exists.', **ctx}, status=400)

        user = User.objects.create_user(username=email, email=email, password=password)
        staff = Staff(user=user, email=email, designation=designation, department=_resolve_dept(request, perms, user_dept))
        staff.set_password(password)
        staff.save()
        return redirect('index')
    return render(request, 'add_staff.html', {'departments': depts, 'allowed_roles': allowed_roles, **perms})


@login_required
def delete_staff(request, staff_id):
    _, _, perms = _context(request.user)
    if not perms['can_delete_staff']:
        raise PermissionDenied("Not allowed.")
    staff = get_object_or_404(Staff, id=staff_id)
    if staff.user:
        staff.user.delete()
    staff.delete()
    return redirect('index')