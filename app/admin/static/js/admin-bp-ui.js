/**
 * 后台：用 layer 替代原生 alert / confirm 回退
 */
(function (global) {
    'use strict';

    function getLayer() {
        return global.layer
            || (global.parent && global.parent.layer)
            || (global.top && global.top.layer);
    }

    var nativeAlert = global.alert;
    var nativeConfirm = global.confirm;

    global.alert = function (msg) {
        var ly = getLayer();
        var text = String(msg == null ? '' : msg);
        if (ly && ly.msg) {
            ly.msg(text, { icon: 0, time: 2800 });
            return;
        }
        if (ly && ly.alert) {
            ly.alert(text, { title: '提示', btn: ['确定'] });
            return;
        }
        nativeAlert(text);
    };
})(window);
