//bootstrap4 tooltips
$(function () {
    $('[data-toggle="tooltip"]').tooltip();

    // 移动端侧边栏
    $('#bp-sidebar-toggle').on('click', function () {
        $('#bp-sidebar').toggleClass('open');
        $('#bp-overlay').toggleClass('show');
    });
    $('#bp-overlay').on('click', function () {
        $('#bp-sidebar').removeClass('open');
        $(this).removeClass('show');
    });

    // 站内通知
    var $notifyBtn = $('#bp-notify-btn');
    var $notifyPanel = $('#bp-notify-panel');
    if ($notifyBtn.length) {
        function escapeHtml(text) {
            return String(text == null ? '' : text)
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#39;');
        }

        function renderNotifyPanel(res) {
            var html = '<div class="bp-notify-panel-head">通知</div><ul class="bp-notify-list">';
            (res.items || []).forEach(function (n) {
                var title = escapeHtml(n.title);
                var content = escapeHtml(n.content);
                var link = n.link ? escapeHtml(n.link) : '';
                html += '<li class="bp-notify-item">';
                if (link) {
                    html += '<a href="' + link + '"><strong>' + title + '</strong><br><small>' + content + '</small></a>';
                } else {
                    html += '<strong>' + title + '</strong><br><small>' + content + '</small>';
                }
                html += '</li>';
            });
            if (!res.items || !res.items.length) {
                html += '<li class="bp-notify-empty">暂无通知</li>';
            }
            html += '</ul>';
            $notifyPanel.html(html).prop('hidden', false);
        }

        $.get('/notifications/', function (res) {
            if (res.code === 1 && res.unread > 0) {
                $('#bp-notify-badge').text(res.unread).addClass('show');
            }
        });

        $notifyBtn.on('click', function (e) {
            e.stopPropagation();
            if (!$notifyPanel.prop('hidden')) {
                $notifyPanel.prop('hidden', true);
                return;
            }
            $.get('/notifications/', function (res) {
                if (res.code !== 1) return;
                renderNotifyPanel(res);
                $.post('/notifications/read/', JSON.stringify({}), function () {
                    $('#bp-notify-badge').removeClass('show');
                }, 'json');
            });
        });

        $notifyPanel.on('click', function (e) {
            e.stopPropagation();
        });
        $(document).on('click', function () {
            $notifyPanel.prop('hidden', true);
        });
    }
});
//回到顶部和评论
$(window).scroll(function () {
    const toTop = $('#to-top');
    const toCom = $('#go-to-com');
    const changeTheme = $('#change-theme');
    toTop.hide();
    toCom.hide();
    changeTheme.hide();
    if ($(window).scrollTop() >= 600) {
        toTop.show();
        toCom.show();
        changeTheme.show();
    }
});
$("#to-top").click(function () {
    const speed = 400; //滑动的速度
    $('body,html').animate({
        scrollTop: 0
    }, speed);
    return false;
});
//标题栏鼠标滑过显示下拉
$(function () {
    const $dropdownLi = $('ul.navbar-nav > li.dropdown');
    $dropdownLi.mouseover(function () {
        $(this).addClass('show');
        $(this).children('a.dropdown-toggle').attr('aria-expanded', 'true');
        $(this).children('div.dropdown-menu').addClass('show')
    }).mouseout(function () {
        $(this).removeClass('show');
        $(this).children('a.dropdown-toggle').attr('aria-expanded', 'false');
        $(this).children('div.dropdown-menu').removeClass('show')
    })

    // 顶栏用户菜单：消除头像与下拉间隙，支持点击展开
    const $userMenu = $('.bp-user-menu');
    $userMenu.on('click', '.bp-user-avatar', function (e) {
        e.preventDefault();
        e.stopPropagation();
        const $parent = $(this).closest('.bp-user-menu');
        $userMenu.not($parent).removeClass('is-open');
        $parent.toggleClass('is-open');
    });
    $userMenu.on('click', function (e) {
        e.stopPropagation();
    });
    $(document).on('click', function () {
        $userMenu.removeClass('is-open');
    });
});

//锚点平滑移动到指定位置
function TOC_FUN(A) {
    $(A).click(function () {
        const href = $(this).attr('href');
        // $(A).css("color", "#0099ff");
        // $(this).css("color", "#10b981");
        // $(this).addClass('active');
        $('html, body').animate({
            scrollTop: $($.attr(this, 'href')).offset().top - 55
        }, 500);
        history.pushState(null, null, href); // 更新URL，显示 #
    })
    return true
}

$(TOC_FUN('.toc a,.to-com,#go-to-com,.subject-topic-li a'));

//文章內容图片点击放大，使用bootstrap4的modal模块
$(".article-body img").click(function () {
    $("#img-to-big img")[0].src = this.src;
    $("#img-to-big").modal('show');
})

//添加暗色主题css
function addDarkTheme() {
    let _link = document.getElementById("theme-css-dark")
    if (!_link) {
        const link = document.createElement('link');
        link.type = 'text/css';
        link.id = "theme-css-dark"; // 加上id方便后面好查找到进行删除
        link.rel = 'stylesheet';
        link.href = '/cstatics/css/night.css';
        $("head").append(link);
    }
    const changeThemeI = $('#change-theme i');
    changeThemeI.removeClass('fa-moon-o');
    changeThemeI.addClass('fa-sun-o');

    $("#theme-img").attr("src", $('#theme-img').data('darkico'));
}

// 删除暗色主题
function removeDarkTheme() {
    $('#theme-css-dark').remove();
    const changeThemeI = $('#change-theme i');
    changeThemeI.removeClass('fa-sun-o');
    changeThemeI.addClass('fa-moon-o');

    $("#theme-img").attr("src", $("#theme-img").data('lightico'));
}

//切换主题按钮，根据cookies切换主题
$("#change-theme").click(function () {
    const theme_key = "toggleTheme";
    const theme_value = Cookies.get(theme_key);
    if (theme_value === "dark") {
        Cookies.set(theme_key, "light", {
            expires: 180,
            path: '/'
        });
        removeDarkTheme();
    } else {
        Cookies.set(theme_key, "dark", {
            expires: 180,
            path: '/'
        });
        addDarkTheme();
    }
})

//切换主题按钮，根据cookies切换主题
$("#theme-img").click(function(){
    var theme_key = "toggleTheme";
    var theme_value = Cookies.get(theme_key);
    if (theme_value == "dark"){
        Cookies.set(theme_key, "light", {
            expires: 180,
            path: '/'
        });
        removeDarkTheme();
    } else {
        Cookies.set(theme_key, "dark", {
            expires: 180,
            path: '/'
        });
        addDarkTheme();
    }
})

// 页面到某个标题则将标题高亮
$(document).ready(function () {
    $(window).scroll(function () {
        const scrollPos = $(document).scrollTop();
        // 遍历每个导航链接
        $('.toc ul li a').each(function () {
            const target = $(this).attr('href');

            // 检查滚动位置与目标节的位置关系
            if ($(target).length && $(target).offset().top <= scrollPos + 56) {
                // 移除所有导航链接的激活状态
                $('.toc ul li a').removeClass('active');
                // 为当前可见的目标节的导航链接添加激活状态
                $(this).addClass('active');
            }
        });
        // 获取评论区的位置，如果到了评论区则取消所有导航的active
        const commentBlock = $('#comment-block');
        if ($(commentBlock).length && $(commentBlock).offset().top <= scrollPos + 200) {
            // 移除所有导航链接的激活状态
            $('.toc ul li a').removeClass('active');
        }
    });
});

//无论何时你发送 AJAX POST 请求，为其添加 X-CSRFToken 头
$(function () {
    var csrftoken = $('meta[name=csrf-token]').attr('content')

    $.ajaxSetup({
        beforeSend: function(xhr, settings) {
            if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
                xhr.setRequestHeader("X-CSRFToken", csrftoken)
            }
        }
    })
});