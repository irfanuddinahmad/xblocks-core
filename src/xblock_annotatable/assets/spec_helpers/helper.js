/*
 * Test environment for the Annotatable XBlock JS specs.
 *
 * In the LMS, the jQuery qTip plugin is loaded globally and annotatable.js calls
 * `$(el).qtip(...)` on each highlighted span. The openedx-platform karma setup stubbed it
 * (`$.fn.qtip = jasmine.createSpy(...)` in xmodule/js/spec/helper.js); this no-op stub does
 * the same, which is enough for the constructor to run.
 */
(function($) {
    'use strict';

    if (!$.fn.qtip) {
        $.fn.qtip = function() {
            return this;
        };
    }

    jasmine.getFixtures().fixturesPath = 'base/fixtures';
}(jQuery));
