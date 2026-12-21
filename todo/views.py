import json
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from .models import Task


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    error = ''
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('home')
        error = 'Invalid username or password!'
    return render(request, 'todo/login.html', {'error': error})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    error = ''
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        if User.objects.filter(username=username).exists():
            error = 'Username already taken!'
        else:
            user = User.objects.create_user(username=username, password=password)
            login(request, user)
            return redirect('home')
    return render(request, 'todo/register.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('login')



import json
from datetime import date
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from .models import Task

# ... keep your login_view, register_view, and logout_view here ...

@login_required(login_url='login')
def home(request):
    today = date.today()
    user_tasks = Task.objects.filter(user=request.user).exclude(due_date__isnull=True)

    # 1. Build Task Counts per Date for Calendar Badges
    date_stats = {}
    for t in user_tasks:
        d_str = str(t.due_date)
        if d_str not in date_stats:
            date_stats[d_str] = {'total': 0, 'completed': 0}
        date_stats[d_str]['total'] += 1
        if t.completed:
            date_stats[d_str]['completed'] += 1
    date_stats_json = json.dumps(date_stats)

    # 2. Monthly Productivity Summary (for the current month)
    month_tasks = user_tasks.filter(due_date__year=today.year, due_date__month=today.month)
    m_total = month_tasks.count()
    m_completed = month_tasks.filter(completed=True).count()
    m_pending = m_total - m_completed

    # 3. Upcoming Tasks Strip (today & future incomplete tasks, max 4)
    upcoming = user_tasks.filter(due_date__gte=today, completed=False).order_by('due_date', 'reminder_time')[:4]
    upcoming_html = ''
    for u in upcoming:
        time_str = f" • ⏰ {u.reminder_time.strftime('%I:%M %p')}" if u.reminder_time else ""
        upcoming_html += f"""
        <a href="/day/{u.due_date}/" class="upcoming-chip">
            <span class="chip-date">📅 {u.due_date}</span>
            <span class="chip-title">{u.title}{time_str}</span>
        </a>
        """
    if not upcoming_html:
        upcoming_html = "<span style='color:#888; font-size:13px;'>🎉 No upcoming pending tasks! Click any date below to plan ahead.</span>"

    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Anjali's Calendar</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Arial, sans-serif; }}
        body {{ background: #ffe6f2; color: #333; padding: 20px; }}
        .top-bar {{
            max-width: 900px; margin: 0 auto 20px; display: flex;
            justify-content: space-between; align-items: center;
            background: white; padding: 12px 20px; border-radius: 12px;
            box-shadow: 0 4px 12px rgba(214, 51, 132, 0.1);
        }}
        .user-info {{ color: #d63384; font-weight: bold; }}
        .logout-btn {{
            background: #ffe6f2; color: #d63384; padding: 6px 14px;
            border-radius: 8px; text-decoration: none; font-weight: bold; font-size: 14px;
        }}
        h1 {{ text-align: center; color: #d63384; margin-bottom: 18px; font-size: 2rem; }}

        /* Monthly Stats Bar */
        .stats-row {{
            max-width: 900px; margin: 0 auto 18px;
            display: grid; grid-template-columns: repeat(3, 1fr); gap: 15px;
        }}
        .stat-card {{
            background: white; padding: 15px; border-radius: 14px; text-align: center;
            box-shadow: 0 4px 12px rgba(214, 51, 132, 0.08);
        }}
        .stat-num {{ font-size: 1.6rem; font-weight: bold; color: #d63384; }}
        .stat-label {{ font-size: 12px; color: #777; font-weight: 600; text-transform: uppercase; margin-top: 4px; }}

        /* Upcoming Strip */
        .upcoming-box {{
            max-width: 900px; margin: 0 auto 20px; background: white;
            padding: 15px 20px; border-radius: 14px;
            box-shadow: 0 4px 12px rgba(214, 51, 132, 0.08);
        }}
        .upcoming-title {{ font-size: 13px; font-weight: bold; color: #d63384; margin-bottom: 10px; }}
        .upcoming-list {{ display: flex; flex-wrap: wrap; gap: 10px; }}
        .upcoming-chip {{
            display: inline-flex; align-items: center; gap: 8px;
            background: #fff0f6; border: 1px solid #ffb3d9; padding: 6px 12px;
            border-radius: 20px; text-decoration: none; color: #333; font-size: 13px;
            transition: all 0.2s;
        }}
        .upcoming-chip:hover {{ background: #ffe6f2; border-color: #d63384; }}
        .chip-date {{ color: #d63384; font-weight: bold; }}

        /* Calendar Card */
        .calendar-card {{
            max-width: 900px; margin: 0 auto; background: white;
            border-radius: 16px; padding: 25px;
            box-shadow: 0 6px 20px rgba(214, 51, 132, 0.12);
        }}
        .cal-header {{
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 20px;
        }}
        .cal-header h2 {{ color: #d63384; font-size: 1.5rem; }}
        .nav-btn {{
            background: #d63384; color: white; border: none; padding: 8px 16px;
            border-radius: 8px; font-weight: bold; cursor: pointer; font-size: 14px;
        }}
        .nav-btn:hover {{ background: #b8256f; }}
        .cal-grid {{
            display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px;
            text-align: center;
        }}
        .day-name {{
            font-weight: bold; color: #d63384; padding: 10px 0;
            background: #fff0f6; border-radius: 8px; font-size: 14px;
        }}
        .day-cell {{
            height: 82px; border: 1px solid #ffd6e7; border-radius: 10px;
            padding: 8px; text-align: left; font-weight: 600; color: #444;
            cursor: pointer; transition: all 0.2s; background: #fff;
            display: flex; flex-direction: column; justify-content: space-between;
        }}
        .day-cell:hover {{ background: #ffe6f2; border-color: #d63384; transform: translateY(-2px); }}
        .day-cell.today {{ background: #fff0f6; border: 2px solid #d63384; color: #d63384; }}
        .day-cell.empty {{ border: none; cursor: default; background: transparent; }}
        .day-cell.empty:hover {{ transform: none; }}

        /* Task Count Badges inside Date Boxes */
        .badge-pending {{
            background: #d63384; color: white; font-size: 11px;
            padding: 2px 7px; border-radius: 10px; align-self: flex-start;
        }}
        .badge-done {{
            background: #28a745; color: white; font-size: 11px;
            padding: 2px 7px; border-radius: 10px; align-self: flex-start;
        }}
        footer {{ text-align: center; margin-top: 25px; color: #d63384; font-weight: 600; }}
    </style>
</head>
<body>
    <div class="top-bar">
        <span class="user-info">👋 Hi, {request.user.username}!</span>
        <a href="/logout/" class="logout-btn">Log Out</a>
    </div>

    <h1>📅 MY TASK CALENDAR</h1>

    <!-- Monthly Productivity Summary -->
    <div class="stats-row">
        <div class="stat-card">
            <div class="stat-num">{m_total}</div>
            <div class="stat-label">This Month's Tasks</div>
        </div>
        <div class="stat-card">
            <div class="stat-num" style="color:#28a745;">{m_completed}</div>
            <div class="stat-label">Completed</div>
        </div>
        <div class="stat-card">
            <div class="stat-num" style="color:#e67e22;">{m_pending}</div>
            <div class="stat-label">Pending</div>
        </div>
    </div>

    <!-- Upcoming Tasks Strip -->
    <div class="upcoming-box">
        <div class="upcoming-title">⚡ UPCOMING TASKS</div>
        <div class="upcoming-list">{upcoming_html}</div>
    </div>

    <!-- Monthly Calendar Grid -->
    <div class="calendar-card">
        <div class="cal-header">
            <button class="nav-btn" onclick="changeMonth(-1)">◀ Prev</button>
            <h2 id="monthYear"></h2>
            <button class="nav-btn" onclick="changeMonth(1)">Next ▶</button>
        </div>
        <div class="cal-grid" id="calendarGrid"></div>
    </div>

    <footer>Made by Anjali ❤️</footer>

    <script>
        const dateStats = {date_stats_json};
        let currentDate = new Date();

        function renderCalendar() {{
            const year = currentDate.getFullYear();
            const month = currentDate.getMonth();
            const monthNames = ["January", "February", "March", "April", "May", "June",
                                "July", "August", "September", "October", "November", "December"];
            document.getElementById("monthYear").innerText = monthNames[month] + " " + year;

            const grid = document.getElementById("calendarGrid");
            grid.innerHTML = "";

            const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
            days.forEach(d => {{
                grid.innerHTML += `<div class="day-name">${{d}}</div>`;
            }});

            const firstDay = new Date(year, month, 1).getDay();
            const daysInMonth = new Date(year, month + 1, 0).getDate();
            const today = new Date();

            for (let i = 0; i < firstDay; i++) {{
                grid.innerHTML += `<div class="day-cell empty"></div>`;
            }}

            for (let day = 1; day <= daysInMonth; day++) {{
                const mm = String(month + 1).padStart(2, '0');
                const dd = String(day).padStart(2, '0');
                const dateStr = `${{year}}-${{mm}}-${{dd}}`;
                const isToday = (day === today.getDate() && month === today.getMonth() && year === today.getFullYear()) ? "today" : "";

                let badgeHtml = "";
                if (dateStats[dateStr]) {{
                    const stat = dateStats[dateStr];
                    if (stat.completed === stat.total) {{
                        badgeHtml = `<span class="badge-done">✅ All Done</span>`;
                    }} else {{
                        const left = stat.total - stat.completed;
                        badgeHtml = `<span class="badge-pending">${{left}} pending</span>`;
                    }}
                }}

                            grid.innerHTML += `
                <div class="day-cell" onclick="window.location.href='/day/${{dateStr}}/'">
                    <div class="day-num">${{day}}</div>
                    ${{badgeHtml}}
                </div>
            `;
        }}
    }}

    function changeMonth(step) {{
        currentDate.setMonth(currentDate.getMonth() + step);
        renderCalendar();
    }}

    renderCalendar();
    </script>
</body>
</html>
"""
    return HttpResponse(html)

@login_required(login_url='login')
def day_tasks(request, date_str):
    if request.GET.get('task'):
        title = request.GET.get('task')
        reminder_time = request.GET.get('reminder_time') or None
        Task.objects.create(
            user=request.user,
            title=title,
            due_date=date_str,
            reminder_time=reminder_time
        )
        return redirect('day_tasks', date_str=date_str)

    # Calculate Total Points & Level across all user tasks
    total_completed_all = Task.objects.filter(user=request.user, completed=True).count()
    xp_points = total_completed_all * 10
    level = (xp_points // 50) + 1

    if level == 1:
        rank_title = "🌱 Starter"
    elif level == 2:
        rank_title = "⚡ Focused"
    elif level == 3:
        rank_title = "🔥 Achiever"
    else:
        rank_title = "👑 Productivity Master"

    tasks = Task.objects.filter(user=request.user, due_date=date_str).order_by('completed', 'reminder_time')
    total_tasks = tasks.count()
    completed_tasks = tasks.filter(completed=True).count()
    progress_percent = int((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0

    # Reward Banner when a task is just completed
    reward_banner = ''
    if request.GET.get('reward') == '1':
        if total_tasks > 0 and completed_tasks == total_tasks:
            reward_banner = (
                "<div class='reward-banner'>"
                "🏆 <strong>ALL TASKS COMPLETED!</strong> +10 XP & Day Mastery Bonus! 🎉"
                "</div>"
            )
        else:
            reward_banner = (
                "<div class='reward-banner'>"
                f"🎉 <strong>Awesome job!</strong> You earned <strong>+10 XP</strong>! (Total: {xp_points} XP)"
                "</div>"
            )

    items = ''
    reminders_js = []
    for t in tasks:
        icon = '✅' if t.completed else '⬜'
        text_style = 'text-decoration: line-through; color: #888;' if t.completed else 'color: #333; font-weight: 500;'
        time_badge = ''
        if t.reminder_time:
            formatted_time = t.reminder_time.strftime('%I:%M %p')
            time_badge = f"<span class='time-badge'>⏰ {formatted_time}</span>"
            if not t.completed:
                safe_title = t.title.replace("'", "\\'")
                reminders_js.append(f"{{title: '{safe_title}', time: '{t.reminder_time.strftime('%H:%M')}'}}")

        items += (
            f"<li class='task-item'>"
            f"<div class='task-left'>"
            f"<a href='/toggle/{t.id}/' class='check-btn'>{icon}</a>"
            f"<span style='{text_style}'>{t.title}</span>"
            f"</div>"
            f"<div class='task-right'>{time_badge}<a href='/delete/{t.id}/' class='del-btn'>❌</a></div>"
            f"</li>"
        )

    empty_msg = "<p style='text-align:center; color:#999; padding: 20px 0;'>No tasks planned for this day yet!</p>"
    task_list_html = items if items else empty_msg
    reminders_array = "[" + ",".join(reminders_js) + "]"

    html = (
        f"<!DOCTYPE html><html><head><title>Tasks for {date_str}</title>"
        "<style>"
        "* { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Arial, sans-serif; }"
        "body { background: #ffe6f2; color: #333; padding: 30px 20px; }"
        ".container { max-width: 540px; margin: 0 auto; background: white; border-radius: 16px; padding: 25px; box-shadow: 0 6px 20px rgba(214, 51, 132, 0.12); }"
        ".header-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }"
        ".back-btn { color: #d63384; text-decoration: none; font-weight: bold; font-size: 14px; }"
        ".xp-badge { background: #fff0f6; border: 1px solid #ffb3d9; color: #d63384; padding: 5px 12px; border-radius: 20px; font-size: 13px; font-weight: bold; }"
        "h2 { color: #d63384; margin-bottom: 15px; text-align: center; }"
        ".reward-banner { background: #d4edda; border: 1px solid #28a745; color: #155724; padding: 12px; border-radius: 10px; text-align: center; margin-bottom: 15px; font-size: 14px; animation: popIn 0.3s ease; }"
        "@keyframes popIn { from { transform: scale(0.95); opacity: 0; } to { transform: scale(1); opacity: 1; } }"
        ".progress-box { background: #fff0f6; padding: 12px 15px; border-radius: 12px; margin-bottom: 20px; }"
        ".progress-header { display: flex; justify-content: space-between; font-size: 13px; font-weight: bold; color: #d63384; margin-bottom: 6px; }"
        ".progress-track { width: 100%; height: 10px; background: #ffd6e7; border-radius: 10px; overflow: hidden; }"
        f".progress-fill {{ width: {progress_percent}%; height: 100%; background: #d63384; transition: width 0.3s ease; }}"
        "form { display: flex; gap: 8px; margin-bottom: 20px; }"
        "input[type='text'] { flex: 2; padding: 12px; border: 2px solid #ffb3d9; border-radius: 8px; outline: none; font-size: 14px; }"
        "input[type='time'] { flex: 1; padding: 10px; border: 2px solid #ffb3d9; border-radius: 8px; color: #555; font-size: 13px; }"
        "button { padding: 12px 18px; background: #d63384; color: white; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; }"
        "ul { list-style: none; }"
        ".task-item { display: flex; justify-content: space-between; align-items: center; background: #fff0f6; border-left: 4px solid #d63384; padding: 12px 15px; margin-bottom: 10px; border-radius: 8px; }"
        ".task-left, .task-right { display: flex; align-items: center; gap: 10px; }"
        ".time-badge { background: #ffe6f2; color: #d63384; padding: 3px 8px; border-radius: 10px; font-size: 12px; font-weight: 600; }"
        ".check-btn, .del-btn { text-decoration: none; font-size: 16px; }"
        "</style></head><body>"
        "<div class='container'>"
        "<div class='header-row'>"
        "<a href='/calendar/' class='back-btn'>← Back to Calendar</a>"
        f"<span class='xp-badge'>{rank_title} • {xp_points} XP</span>"
        "</div>"
        f"<h2>📌 Tasks for {date_str}</h2>"
        f"{reward_banner}"
        "<div class='progress-box'>"
        f"<div class='progress-header'><span>Daily Progress</span><span>{completed_tasks}/{total_tasks} ({progress_percent}%)</span></div>"
        "<div class='progress-track'><div class='progress-fill'></div></div>"
        "</div>"
        f"<form><input type='text' name='task' placeholder='Add task for {date_str}...' required>"
        "<input type='time' name='reminder_time' title='Optional Reminder Time'>"
        "<button type='submit'>Add</button></form>"
        f"<ul>{task_list_html}</ul>"
        "</div>"
        "<script>"
        f"const reminders = {reminders_array};"
        "const alerted = new Set();"
        "setInterval(() => {"
        "  const now = new Date();"
        "  const currentHM = now.toTimeString().slice(0, 5);"
        "  reminders.forEach(r => {"
        "    if (r.time === currentHM && !alerted.has(r.title + r.time)) {"
        "      alerted.add(r.title + r.time);"
        "      alert('⏰ Reminder: ' + r.title);"
        "    }"
        "  });"
        "}, 5000);"
        "</script>"
        "</body></html>"
    )
    return HttpResponse(html)


@login_required(login_url='login')
def toggle_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.completed = not task.completed
    task.save()
    if task.due_date:
        # Add ?reward=1 only when marking a task as completed
        if task.completed:
            return redirect(f'/day/{task.due_date}/?reward=1')
        return redirect(f'/day/{task.due_date}/')
    return redirect('home')


@login_required(login_url='login')
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    date_str = task.due_date
    task.delete()
    if date_str:
        return redirect('day_tasks', date_str=date_str)
    return redirect('home')
