/*
The name must not be `XMLEditingDescriptor`: the platform defines a global with that name for
other blocks' XML editors (xmodule/js/src/raw/edit/xml.js), and this file would replace it.
*/
function AnnotatableEditor(runtime, element) {
    var saveButtonSelector = '.save-button';
    var cancelButtonSelector = '.cancel-button';
    var editBoxSelector = '.edit-box';
    var _debug = false;

    /*
    Use this block's translation catalog (window.XBlockAnnotatableI18N, loaded by the
    block's view) and fall back to the platform's global catalog.
    */
    function gettext(msgid) {
        var catalog = window.XBlockAnnotatableI18N || window;
        return catalog.gettext ? catalog.gettext(msgid) : msgid;
    }

    var el = element;

    var textarea = $(editBoxSelector, el)[0];
    if (!textarea) {
        console.error('Error: Textarea with class "edit-box" not found.');
        return;
    }

    var editBox = CodeMirror.fromTextArea(textarea, {
        mode: 'xml',
        lineNumbers: true,
        lineWrapping: true
    });

    if (_debug) {
        console.log('loaded AnnotatableEditor');
    }

    function init() {
        initEvents();
    }

    function initEvents() {
        $(saveButtonSelector, el).on('click', onClickSave);
        $(cancelButtonSelector, el).on('click', onClickCancel);
    }

    function onClickSave(e) {
        e.preventDefault();
        submit();
    }

    function onClickCancel(e) {
        e.preventDefault();
        closeEditor();
    }

    function save() {
        return {
            data: editBox.getValue()
        };
    }

    function submit() {
        var handlerUrl = runtime.handlerUrl(el, 'submit_studio_edits');
        runtime.notify('save', {state: 'start', message: gettext('Saving...')});
        var data = save();

        $.ajax({
            type: 'POST',
            url: handlerUrl,
            data: JSON.stringify(data),
            dataType: 'json',
            success: function(response) {
                runtime.notify('save', {state: 'end'});
            }
        }).fail(function(jqXHR) {
            var message = gettext('There was an issue saving the settings. Please try again.');
            runtime.notify('error', {title: gettext('Unable to save'), message: message});
        });
    }

    function closeEditor() {
        runtime.notify('cancel', {});
    }

    init();
}
