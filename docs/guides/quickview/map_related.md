
# Map-related features

<script setup>
import MdiIcon from "../../.vitepress/theme/MdiIcon.vue";
</script>

QuickView provides various map-related controls, as explained below.

[[toc]]

## Map projection {#map-projections}

![Map projections and latitude–longitude grid-line spacing](./screenshots/map_projections.png){ width="50%", align=right }

The map projection used for the contour plots can be changed through the mini-menu opened by clicking <MdiIcon name="mdi-earth" label="Map Projection" /> in the vertical toolbar.
The red outlines in the screenshot mark the toolbar button and the open menu.
The projection can also be selected using the following keyboard shortcuts:

- `C` for **Cylindrical Equidistant**
- `R` for **Robinson**
- `M` for **Mollweide**
- `N` for **Spherical**

The bottom portion of the same mini-menu contains **Lat-lon grid line spacing**
and **Coastline resolution**. Selecting **None** hides the coastlines entirely.

## Plot background color {#plot-background-color}

QuickView uses ParaView's "dark gradient" as the default plot background.
Depending on the map projection and colormap, however, a different background
color may improve visual contrast. For example, with the spherical projection,
a lighter background can make the boundary of the globe easier to distinguish.
For other projections, changing the background may help distinguish regions
whose data colors are similar to the default background.

Starting in version 2.10.0, the plot background color can be changed through
the mini-menu opened by clicking <MdiIcon name="mdi-format-color-fill" label="Background Colors" />
in the vertical toolbar.
The screenshot below shows the default dark gradient on the left and light gray on the right.

![Plot background color choices](./screenshots/plot_background_color.png){ width="100%" }



## Geographical region {#geographical-region}

The geographical region displayed in the contour plots—defined by its latitude
and longitude bounds—can be adjusted using the range sliders in the
latitude–longitude cropping panel. The panel is opened by clicking <MdiIcon name="mdi-web" label="Lat/Lon cropping" /> in the vertical toolbar.

The red outlines in the screenshot below mark the **Longitude** and **Latitude**
sliders. On each slider, the full available range is shown in gray, while the
range being displayed is shown in black and reported numerically above the slider.

![Latitude and longitude range sliders](./screenshots/latlon_range_sliders.png){ width="100%" }


## Map center {#map-center}

Click <MdiIcon name="mdi-image-filter-center-focus-strong" label="Toggle center location" />
between the latitude and longitude range sliders to show text boxes for specifying
the longitude and latitude of the map center. The red outline in each
screenshot below marks these fields.

- With the **spherical projection**, QuickView rotates the globe so that the
  specified geographical location faces the viewer
  and appears at the center of the visible globe. Both the **Longitude** and
  **Latitude** fields can be adjusted.

  ![Map center, spherical projection](./screenshots/map_center_spherical.png){ width="100%" }

- For the **cylindrical equidistant, Robinson, and Mollweide projections**,
  the projection remains centered on the equator. The **Latitude** field
  is therefore grayed out. Use the **Longitude** field to specify the longitude
  of the map center.

  ![Map center, Robinson projection](./screenshots/map_center_Robinson.png){ width="100%" }

When the center longitude is changed, the longitude slider’s available range
automatically adjusts to span from 180° west of the new center to 180°
east of it. The latitude slider always spans from 90°S to 90°N.
