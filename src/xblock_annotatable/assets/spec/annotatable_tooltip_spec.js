/*
 * The popup that shows an annotation. The block draws it itself, so that it works on every page
 * that renders the block, without a tooltip plugin (openedx/xblocks-core#381).
 */
describe('Annotatable popup', function() {
    var block, spans;

    function visibleTips() {
        return $('.annotatable-tooltip:visible');
    }

    function hover(span) {
        span.trigger('mouseenter');
        jasmine.clock().tick(100);
    }

    beforeEach(function() {
        jasmine.clock().install();
        loadFixtures('annotatable.html');
        block = $('.xblock-student_view.xmodule_AnnotatableModule');
        // The styles that annotatable.css gives the popup and its container.
        block.find('.annotatable-wrapper').css('position', 'relative');
        spans = block.find('.annotatable-span');
    });

    afterEach(function() {
        jasmine.clock().uninstall();
    });

    describe('with one block', function() {
        beforeEach(function() {
            Annotatable({}, block[0]);
        });

        it('does not need the qTip plugin', function() {
            expect($.fn.qtip).toBeUndefined();
        });

        it('shows the title, comment and reply link of the hovered span', function() {
            expect(visibleTips().length).toBe(0);
            hover(spans.eq(0));

            expect(visibleTips().length).toBe(1);
            expect(visibleTips().find('.annotatable-tooltip-title').text()).toBe('Your Title Here');
            expect(visibleTips().find('.annotatable-comment').text()).toBe('Agamemnon says...');
            expect(visibleTips().find('.annotatable-reply').text()).toBe('Reply to Annotation');
            expect(visibleTips().find('.annotatable-reply').data('problem-id')).toBe(0);
        });

        it('uses a default title', function() {
            hover(spans.eq(1));
            expect(visibleTips().find('.annotatable-tooltip-title').text()).toBe('Commentary');
        });

        it('shows on click, and stays open on another click', function() {
            spans.eq(0).click();
            expect(visibleTips().length).toBe(1);
            spans.eq(0).click();
            jasmine.clock().tick(1000);
            expect(visibleTips().length).toBe(1);
        });

        it('does not show if the mouse only passes over the span', function() {
            spans.eq(0).trigger('mouseenter');
            jasmine.clock().tick(50);
            spans.eq(0).trigger('mouseleave');
            jasmine.clock().tick(1000);
            expect(visibleTips().length).toBe(0);
        });

        it('hides after a delay when the mouse leaves the span', function() {
            hover(spans.eq(0));
            spans.eq(0).trigger('mouseleave');
            jasmine.clock().tick(400);
            expect(visibleTips().length).toBe(1);
            jasmine.clock().tick(200);
            expect(visibleTips().length).toBe(0);
        });

        it('stays open while the mouse is over the popup', function() {
            hover(spans.eq(0));
            spans.eq(0).trigger('mouseleave');
            jasmine.clock().tick(100);
            visibleTips().trigger('mouseenter');
            jasmine.clock().tick(1000);
            expect(visibleTips().length).toBe(1);

            visibleTips().trigger('mouseleave');
            jasmine.clock().tick(600);
            expect(visibleTips().length).toBe(0);
        });

        it('switches to the next span that is hovered', function() {
            hover(spans.eq(0));
            spans.eq(0).trigger('mouseleave');
            hover(spans.eq(1));
            jasmine.clock().tick(1000);
            expect(visibleTips().length).toBe(1);
            expect(visibleTips().find('.annotatable-comment').text()).toBe('When Zeus speaks...');
        });

        it('is placed above the span and inside the window', function() {
            block.css('padding-top', '300px');
            $('<style>.annotatable-tooltip { position: absolute; }</style>').appendTo(block);
            hover(spans.eq(0));

            var tip = visibleTips()[0].getBoundingClientRect();
            var span = spans[0].getClientRects()[0];
            expect(Math.abs(span.top - tip.bottom - 3)).toBeLessThan(1);
            expect(tip.left).not.toBeLessThan(0);
            expect(tip.right).not.toBeGreaterThan($(window).width());
        });

        it('is hidden, and stays hidden, after "Hide Annotations"', function() {
            hover(spans.eq(0));
            block.find('.annotatable-toggle-annotations').click();
            expect(visibleTips().length).toBe(0);

            hover(spans.eq(0));
            spans.eq(0).click();
            expect(visibleTips().length).toBe(0);

            block.find('.annotatable-toggle-annotations').click();
            hover(spans.eq(0));
            expect(visibleTips().length).toBe(1);
        });
    });

    it('is the only popup open when there are two blocks on the page', function() {
        var second = block.clone().insertAfter(block);
        Annotatable({}, block[0]);
        Annotatable({}, second[0]);

        hover(spans.eq(0));
        hover(second.find('.annotatable-span').eq(1));

        expect(visibleTips().length).toBe(1);
        expect(second.find('.annotatable-tooltip:visible').length).toBe(1);
    });
});
