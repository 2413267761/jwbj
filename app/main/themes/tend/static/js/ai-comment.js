(function () {
    var commentArea = document.getElementById('comment-form');
    if (!commentArea || !window.BpAiService) return;

    var editorBlock = document.getElementById('editor-block');
    if (!editorBlock) return;

    var toolbar = document.createElement('div');
    toolbar.className = 'bp-ai-comment-tools';
    toolbar.innerHTML =
        '<button type="button" class="bp-ai-panel-btn" id="bp-ai-comment-check"><i class="fa fa-shield"></i> AI 检查</button>' +
        '<button type="button" class="bp-ai-panel-btn" id="bp-ai-comment-reply"><i class="fa fa-reply"></i> 参考回复</button>' +
        '<div id="bp-ai-comment-tip" class="bp-ai-panel-text" style="display:none;margin-top:8px;"></div>';

    var footer = editorBlock.querySelector('.bp-comment-editor-footer');
    if (footer) {
        footer.parentNode.insertBefore(toolbar, footer);
    }

    var articleTitle = document.querySelector('.bp-article-detail h1');
    var title = articleTitle ? articleTitle.textContent : '';

    function showTip(text, err) {
        var tip = document.getElementById('bp-ai-comment-tip');
        if (!tip) return;
        tip.style.display = 'block';
        tip.className = 'bp-ai-panel-text' + (err ? ' bp-ai-panel-error' : '');
        tip.innerHTML = window.BpAiService.formatMd(text);
    }

    document.getElementById('bp-ai-comment-check').addEventListener('click', function () {
        var content = commentArea.value.trim();
        if (!content) { showTip('请先输入评论内容', true); return; }
        BpAiService.postJson('/ai/comment/', { action: 'check', content: content }).then(function (res) {
            if (res.code === 0 && res.data) {
                if (res.data.safe === false) {
                    showTip('⚠ 可能不合适：' + (res.data.reason || '请修改后重试'), true);
                } else {
                    showTip('✓ 内容看起来没问题，可以发表');
                }
            } else {
                showTip(res.msg || '检查失败', true);
            }
        });
    });

    document.getElementById('bp-ai-comment-reply').addEventListener('click', function () {
        var content = commentArea.value.trim();
        if (!content) { showTip('请先输入评论内容', true); return; }
        BpAiService.setLoading({ querySelector: function () { return { '[data-ai-result]': document.getElementById('bp-ai-comment-tip') }; } }, true);
        showTip('生成回复建议中...', false);
        BpAiService.postJson('/ai/comment/', { action: 'reply', content: content, article_title: title }).then(function (res) {
            if (res.code === 0 && res.data) {
                showTip('【博主可参考回复】\n' + res.data.reply);
            } else {
                showTip(res.msg || '生成失败', true);
            }
        });
    });
})();
