/*
 * With two Annotatable blocks on a page, each block's toggles affect only that block,
 * as in the built-in block (its `this.$` searched inside the block's element).
 */
describe('Annotatable with two blocks on the page', function() {
    var first, second;

    beforeEach(function() {
        // Like the platform's helper.js: a spy, so `qtip('api')` returns undefined (no tooltip shown).
        spyOn($.fn, 'qtip');
        loadFixtures('annotatable.html');
        first = $('.xblock-student_view.xmodule_AnnotatableModule');
        second = first.clone().insertAfter(first);
        Annotatable({}, first[0]);
        Annotatable({}, second[0]);
    });

    it('hides only the annotations of the block whose toggle was clicked', function() {
        first.find('.annotatable-toggle-annotations').click();

        expect(first.find('.annotatable-span.hide').length).toBe(3);
        expect(first.find('.annotatable-toggle-annotations').text()).toBe('Show Annotations');
        expect(second.find('.annotatable-span.hide').length).toBe(0);
        expect(second.find('.annotatable-toggle-annotations').text()).toBe('Hide Annotations');
    });

    it('collapses only the instructions of the block whose toggle was clicked', function() {
        second.find('.annotatable-toggle-instructions').click();

        expect(second.find('.annotatable-toggle-instructions').text()).toBe('Expand Instructions');
        expect(first.find('.annotatable-toggle-instructions').text()).toBe('Collapse Instructions');
        expect(first.find('.annotatable-toggle-instructions')).toHaveClass('expanded');
    });
});
