/* JavaScript for LTIBlock. */

function LTIBlock(runtime, element) {
    'use strict';

    /*
    Use this block's translation catalog (window.XBlockLTII18N, loaded by the
    runtime before this file) when it is available, else the page's global gettext.
    */
    function gettext(msgid) {
        var catalog = window.XBlockLTII18N || window;
        return catalog.gettext ? catalog.gettext(msgid) : msgid;
    }

    const $lti = $(element).find('.lti');
    const askToSendUsername = $lti.data('ask-to-send-username') === 'True';
    const askToSendEmail = $lti.data('ask-to-send-email') === 'True';

    // When the lti button is clicked, provide users the option to
    // accept or reject sending their information to a third party
    $(element).on('click', '.link_lti_new_window', function() {
        if (askToSendUsername && askToSendEmail) {
            return confirm(gettext('Click OK to have your username and e-mail address sent to a 3rd party application.\n\nClick Cancel to return to this page without sending your information.'));
        } else if (askToSendUsername) {
            return confirm(gettext('Click OK to have your username sent to a 3rd party application.\n\nClick Cancel to return to this page without sending your information.'));
        } else if (askToSendEmail) {
            return confirm(gettext('Click OK to have your e-mail address sent to a 3rd party application.\n\nClick Cancel to return to this page without sending your information.'));
        } else {
            return true;
        }
    });
}
