# Customer logos

The homepage Customers We Serve marquee reads `company` and `logo` from `testimonials.json`, in file order. Existing testimonial fields are retained as data but are not displayed.

To add or edit a customer, put the real logo in `company-testimonials/logos/` and update the matching JSON entry. Both a company name and logo path are required. Logos use their original aspect ratios; no initials or sample customers are generated.

The marquee duplicates the list for a continuous CSS loop. The copy is hidden from assistive technology. On devices with a fine pointer and hover support, hovering pauses movement; moving away resumes it without resetting the animation. Clicks, keyboard focus and touch taps do not create a paused state. There are no visible playback controls. Reduced motion disables animation and provides a horizontally scrollable list.
