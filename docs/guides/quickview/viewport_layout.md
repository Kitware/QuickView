# Customizing viewport layout

<script setup>
import MdiIcon from "../../.vitepress/theme/MdiIcon.vue";
</script>

The viewport layout control panel lets you change the size and arrangement of
plots in the viewport. To open it, click
the <MdiIcon name="mdi-view-module" label="Viewport layout" /> button in the main toolbar.

::: tip Tip for users of QuickView version 1
QuickView version 1 allowed the user to change the size and placement
of different contour plots by drag-and-drop.
User feedback indicated that freely arranging plots could make the layout difficult
to manage and that restoring a uniform view size was cumbersome.
With these comments in mind, we have changed the mechanisms
of viewport control in version 2.
:::

## View size

To change the number of columns of views (contour plots) in the viewport,
choose **1 column**, **2 columns**, **3 columns**, **4 columns**, or **6 columns**
from the <MdiIcon name="mdi-view-column" label="Column layout" /> menu
on the right of the viewport layout control panel, as shown in the screenshot below.
You can also press `1`, `2`, `3`, `4`, or `6` to choose the corresponding layout.
The viewport is evenly divided into the selected number of columns.
When the user changes the width of their browser window,
the individual views are automatically readjusted.

The same menu also offers two automatic arrangements:

- **Auto** (key `0`): the number of columns is chosen based on the number of
  views being displayed (per group when views are grouped).
- **Auto flow** (key `=`): views are not given a fixed column width and
  instead share the available width of each row equally.

![Viewport column size](./screenshots/viewport_with_column_size_menu.png){ width="100%", align=center }

## Grouped or ungrouped views {#grouped-or-ungrouped}

By default, QuickView groups the contour plots in the viewport by the shape of the loaded variables.
The vertical bar to the left of each group matches the color of its tab
in the [variable selection](./variable_selection) control panel.
The screenshot above shows three variable groups.

This grouping in the viewport can be canceled or reapplied by using
the `G` key or by clicking <MdiIcon name="mdi-focus-field" label="Switch to ungrouped" />
or <MdiIcon name="mdi-apps" label="Switch to grouped" /> in the viewport layout control panel.

## Sequence of variables in the viewport

Each view shows its variable name in the top-left corner. Click the name to
open a drop-down menu, then choose another loaded variable to swap the
positions of the two plots.

- When the plots in the viewport are ungrouped, the drop-down menu
  lists all the other variables that have been loaded. See the example
  in the screenshot below.
- When the plots in the viewport are grouped, the drop-down menu
  lists all the other loaded variables *in the same group* that
  the user can choose from.

![Select variable for a view](./screenshots/variable_selection_in_viewport_when_ungrouped.png){ width="100%", align=center }

## Additional adjustments {#additional-adjustments}

The screenshot below shows additional toggles in the viewport layout control
panel. When clicked, these toggles reveal sliders or buttons for adjusting all
views in the viewport at once. The following subsections explain these controls.


![toggles](./screenshots/viewport_adjustment_toggles_central.png){ width="100%", align=center }


### Aspect ratio of view frames

Click <MdiIcon name="mdi-arrow-expand-vertical" label="Toggle aspect ratio" /> to show the slider
for adjusting the aspect ratio of the view frames by changing their heights.
This can be useful for controlling the blank spaces, especially for
[the spherical projection](./map_related#map-projections) and for [regional plots](./map_related#geographical-region).

![toggles](./screenshots/viewport_aspect_ratio.png){ width="100%", align=center }

### Plot size relative to a view frame (zoom) {#zoom}

Click <MdiIcon name="mdi-magnify-plus-cursor" label="Toggle zoom controls" />
to show the <MdiIcon name="mdi-plus" label="Zoom in" /> and
the <MdiIcon name="mdi-minus" label="Zoom out" /> buttons for changing the plot sizes
with respect to the view frames.
A click on <MdiIcon name="mdi-fit-to-page-outline" label="Auto zoom to fit" />
resets the sizes to fit the frames.

To zoom with the keyboard, press `Shift` + `↑` to zoom in or `Shift` + `↓` to
zoom out. These shortcuts work only while the zoom controls are expanded, i.e.,
when the <MdiIcon name="mdi-magnify-plus-cursor" label="Toggle zoom controls" /> button
is blue and the **+** and **−** buttons are visible.

![toggles](./screenshots/viewport_zoom_in_out_auto.png){ width="100%", align=center }

### Plot location inside a view frame (pan) {#pan}

Click <MdiIcon name="mdi-pan" label="Toggle pan controls" /> to show the four
arrow buttons for moving the plots up, down, left, or right within their view frames.

To pan with the keyboard, press `↑`, `↓`, `←`, or `→`. These shortcuts work only
while the pan controls are expanded, i.e.,
when the <MdiIcon name="mdi-pan" label="Toggle pan controls" /> button is blue
and the four arrow buttons are visible.

![toggles](./screenshots/viewport_pan.png){ width="100%", align=center }
