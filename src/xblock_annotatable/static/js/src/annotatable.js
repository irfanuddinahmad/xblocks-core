function Annotatable(runtime, element) {
    var _debug = false;

    /*
    Use this block's translation catalog (window.XBlockAnnotatableI18N, loaded by the
    block's view) and fall back to the platform's global catalog.
    */
    function gettext(msgid) {
        var catalog = window.XBlockAnnotatableI18N || window;
        return catalog.gettext ? catalog.gettext(msgid) : msgid;
    }

    /*
    Selectors for the annotatable xmodule
    */
    var wrapperSelector = '.annotatable-wrapper';
    var toggleAnnotationsSelector = '.annotatable-toggle-annotations';
    var toggleInstructionsSelector = '.annotatable-toggle-instructions';
    var instructionsSelector = '.annotatable-instructions';
    var spanSelector = '.annotatable-span';
    var replySelector = '.annotatable-reply';

    /*
    Selectors for responding to events from the annotation capa problem type
    */
    var problemInputSelector = 'div.problem .annotation-input';
    var problemReturnSelector = 'div.problem .annotation-return';

    /*
    Popup timing in milliseconds. The hide delay gives the learner time to move the mouse from
    the span to the popup, which contains the reply link.
    */
    var showDelay = 90;
    var hideDelay = 500;

    /*
    Space in pixels between the popup and the annotated text
    */
    var tipGap = 3;

    var annotationsHidden = false;
    var instructionsHidden = false;

    /*
    The block's popup (created when it's first shown), the span it's shown for, and its timers
    */
    var $tip = null;
    var tipSpan = null;
    var showTimer = null;
    var hideTimer = null;

    var $el = $(element);

    /*
    Find elements inside this block only, so that two Annotatable blocks on a page don't
    toggle each other (the built-in block's `this.$`).
    */
    function find(selector) {
        return $(selector, element);
    }

    init();

    function init() {
        initEvents();
        initTips();
        if (_debug) {
            console.log('Annotatable XBlock Loaded');
        }
    }

    function initEvents() {
        annotationsHidden = false;
        instructionsHidden = false;

        /*
        Initialize toggle handlers for the instructions and annotations sections
        */
        find(toggleAnnotationsSelector).on('click', onClickToggleAnnotations);
        find(toggleInstructionsSelector).on('click', onClickToggleInstructions);

        /*
        Initialize handler for 'reply to annotation' events that scroll to
        the associated problem. The reply buttons are part of the popup
        content, which is rendered inside the block (see createTip).
        */
        $el.on('click', replySelector, onClickReply);

        /*
      Initialize handler for 'return to annotation' events triggered from problems.
        1) There are annotationinput capa problems rendered on the page
        2) Each one has an embedded return link (see annotation capa problem template).
      Since the capa problem injects HTML content via AJAX, the best we can do is
      let the click events bubble up to the body and handle them there.
      */
        $(document).on('click', problemReturnSelector, onClickReturn);
    }

    function initTips() {
        /*
        Popups are used to display annotations for highlighted text spans
        */
        find(spanSelector)
            .on('mouseenter', function() {
                scheduleShowTip(this);
            })
            .on('mouseleave', scheduleHideTip)
            .on('click', function() {
                showTip(this);
            });

        $(window).on('resize', function() {
            if (isTipVisible()) {
                positionTip();
            }
        });
    }

    function createTip() {
        /*
        Render the popup as a descendant of the block and *not* the document.body, so that clicks
        on its reply link reach the block's handler.
        */
        return $('<div class="annotatable-tooltip" role="alert" aria-live="polite" aria-atomic="false"></div>')
            .append('<div class="annotatable-tooltip-title"></div>')
            .append('<div class="annotatable-tooltip-content"></div>')
            .on('mouseenter', clearTipTimers)
            .on('mouseleave', scheduleHideTip)
            .hide()
            .appendTo(find(wrapperSelector));
    }

    function clearTipTimers() {
        clearTimeout(showTimer);
        clearTimeout(hideTimer);
    }

    function scheduleShowTip(el) {
        clearTipTimers();
        showTimer = setTimeout(function() {
            showTip(el);
        }, showDelay);
    }

    function scheduleHideTip() {
        clearTipTimers();
        hideTimer = setTimeout(hideTip, hideDelay);
    }

    function showTip(el) {
        clearTipTimers();
        if (annotationsHidden) {
            return;
        }
        $tip = $tip || createTip();
        tipSpan = el;
        $tip.find('.annotatable-tooltip-title').html(makeTipTitle(el));
        $tip.find('.annotatable-tooltip-content').empty().append(makeTipContent(el));

        /*
        Show one popup at a time, also when there are several Annotatable blocks on the page
        */
        $('.annotatable-tooltip').not($tip).hide();
        $tip.show();
        positionTip();
    }

    function hideTip() {
        clearTipTimers();
        if ($tip) {
            $tip.hide();
        }
    }

    function isTipVisible() {
        return Boolean($tip) && $tip.is(':visible');
    }

    function onClickToggleAnnotations(e) {
        toggleAnnotations();
    }

    function onClickToggleInstructions(e) {
        toggleInstructions();
    }

    function onClickReply(e) {
        replyTo(e.currentTarget);
    }

    function onClickReturn(e) {
        returnFrom(e.currentTarget);
    }

    function positionTip() {
        /*
      Center the popup above the span. This also handles an edge case in which a popup is
      displayed above a non-overlapping span like this:

                           (( POPUP ))
                                \/
      text text text ... text text text ...... <span span span>
      <span span span>

      The problem is that the popup looks disconnected from both spans, so
      we should re-position the popup to appear above the span.
      */
        var rects = tipSpan.getClientRects();
        if (!rects.length) {
            return;
        }
        var isNonOverlapping = rects.length === 2 && rects[0].left > rects[1].right;
        var focusRect = rects[0];

        if (isNonOverlapping && rects[1].width >= rects[0].width) {
            /*
            Choose the largest of the two non-overlapping spans and display
            the popup above the center of it
            */
            focusRect = rects[1];
        }

        var tipWidth = $tip.outerWidth();

        /*
        The popup is positioned relative to its container, so we need to factor in offsets
        */
        var containerOffset = find(wrapperSelector).offset();
        var offsetLeft = -containerOffset.left;
        var offsetTop = $(document).scrollTop() - containerOffset.top;
        var tipLeft = offsetLeft + focusRect.left + focusRect.width / 2 - tipWidth / 2;
        var tipTop = offsetTop + focusRect.top - $tip.outerHeight() - tipGap;

        /*
        Make sure the new popup position doesn't clip the edges of the screen
        */
        var winWidth = $(window).width();
        if (tipLeft < offsetLeft) {
            tipLeft = offsetLeft;
        } else if (tipLeft + tipWidth > winWidth + offsetLeft) {
            tipLeft = winWidth + offsetLeft - tipWidth;
        }

        $tip.css({ left: tipLeft, top: tipTop });
    }

    function getSpanForProblemReturn(el) {
        var problemId = $(problemReturnSelector).index(el);
        return find(spanSelector).filter("[data-problem-id='" + problemId + "']");
    }

    function getProblem(el) {
        var problemId = getProblemId(el);
        return $(problemInputSelector).eq(problemId);
    }

    function getProblemId(el) {
        return $(el).data('problem-id');
    }

    function toggleAnnotations() {
        annotationsHidden = !annotationsHidden;
        var hide = annotationsHidden;
        toggleAnnotationButtonText(hide);
        toggleSpans(hide);
        hideTip();
    }

    function toggleAnnotationButtonText(hide) {
        var buttonText = hide ? gettext('Show Annotations') : gettext('Hide Annotations');
        find(toggleAnnotationsSelector).text(buttonText);
    }

    function toggleInstructions() {
        instructionsHidden = !instructionsHidden;
        var hide = instructionsHidden;
        toggleInstructionsButton(hide);
        toggleInstructionsText(hide);
    }

    function toggleInstructionsButton(hide) {
        var txt = hide ? gettext('Expand Instructions') : gettext('Collapse Instructions');
        var cls = hide ? ['expanded', 'collapsed'] : ['collapsed', 'expanded'];
        find(toggleInstructionsSelector).text(txt).removeClass(cls[0]).addClass(cls[1]);
    }

    function toggleInstructionsText(hide) {
        var slideMethod = hide ? 'slideUp' : 'slideDown';
        find(instructionsSelector)[slideMethod]();
    }

    function toggleSpans(hide) {
        find(spanSelector).toggleClass('hide', hide, 250);
    }

    function replyTo(buttonEl) {
        var offset = -20;
        var el = getProblem(buttonEl);
        if (el.length > 0) {
            scrollTo(el, afterScrollToProblem, offset);
        } else if (_debug) {
            console.log('Problem not found. Element:', buttonEl);
        }
    }

    function returnFrom(buttonEl) {
        var offset = -200;
        var el = getSpanForProblemReturn(buttonEl);
        if (el.length > 0) {
            scrollTo(el, afterScrollToSpan, offset);
        } else if (_debug) {
            console.log('Span not found. Element:', buttonEl);
        }
    }

    function scrollTo(el, after, offset) {
        offset = offset || -20;
        if ($(el).length > 0) {
            $('html,body').scrollTo(el, {
                duration: 500,
                onAfter: _once(function() {
                    if (after) {
                        after.call(this, el);
                    }
                }),
                offset: offset,
            });
        }
    }

    function afterScrollToProblem(problemEl) {
        problemEl.effect('highlight', {}, 500);
    }

    function afterScrollToSpan(spanEl) {
        spanEl.addClass('selected', 400, 'swing', function() {
            spanEl.removeClass('selected', 400, 'swing');
        });
    }

    function makeTipContent(el) {
        var comment = createComment($(el).data('comment-body'));
        var reply = createReplyLink(getProblemId(el));
        return $(comment).add(reply);
    }

    function makeTipTitle(el) {
        return $(el).data('comment-title') || gettext('Commentary');
    }

    function createComment(text) {
        return $('<div class="annotatable-comment">' + text + '</div>'); // xss-lint: disable=javascript-concat-html
    }

    function createReplyLink(problemId) {
        var linkText = gettext('Reply to Annotation');
        return $(
            '<a class="annotatable-reply" href="javascript:void(0);" data-problem-id="'
            + problemId
            + '">'
            + linkText
            + '</a>',
        ); // xss-lint: disable=javascript-concat-html
    }

    function _once(fn) {
        var done = false;
        return function() {
            if (!done) {
                fn.call(this);
                done = true;
            }
        };
    }
}
