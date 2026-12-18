"""
Plotly visualization generator with professional BI design standards.
Produces responsive, themed charts with accessible palettes, clean typography,
and protective limits against high-cardinality legends and slow regressions.
"""
from typing import Optional, List, Dict, Any, Union
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from config.settings import settings
from utils.formatting import clean_column_name, format_number
from utils.logging_config import get_logger

logger = get_logger("chart_builder")


class ChartBuilder:
    """Builder for publication-ready Plotly visualizations."""

    DEFAULT_HEIGHT = 400
    PALETTE = settings.PALETTES["primary"]

    @classmethod
    def apply_theme(cls, fig: go.Figure, is_dark: bool = True) -> go.Figure:
        """Apply sleek modern BI styling to any Plotly figure."""
        bg_color = "#111A2D" if is_dark else "#FFFFFF"
        paper_bg = "#111A2D" if is_dark else "#FFFFFF"
        text_color = "#F8FAFC" if is_dark else "#0F172A"
        grid_color = "rgba(32, 43, 66, 0.6)" if is_dark else "rgba(148, 163, 184, 0.25)"

        fig.update_layout(
            paper_bgcolor=paper_bg,
            plot_bgcolor=bg_color,
            font=dict(family="Inter, system-ui, sans-serif", color=text_color, size=12),
            title_font=dict(size=14, color=text_color, family="Inter, system-ui, sans-serif"),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                bgcolor="rgba(0,0,0,0)",
                font=dict(size=10, color=text_color)
            ),
            margin=dict(l=45, r=25, t=45, b=45),
            hoverlabel=dict(
                bgcolor="#0B1020" if is_dark else "#FFFFFF",
                bordercolor="#202B42" if is_dark else "#CBD5E1",
                font_size=12,
                font_family="Inter, sans-serif",
                font_color="#F8FAFC" if is_dark else "#0F172A"
            )
        )

        fig.update_xaxes(
            gridcolor=grid_color,
            zerolinecolor=grid_color,
            showline=True,
            linecolor=grid_color
        )
        fig.update_yaxes(
            gridcolor=grid_color,
            zerolinecolor=grid_color,
            showline=True,
            linecolor=grid_color
        )

        return fig

    @classmethod
    def create_bar_chart(
        cls,
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        title: Optional[str] = None,
        orientation: str = "v",
        color_col: Optional[str] = None,
        is_dark: bool = True
    ) -> go.Figure:
        """Create sleek bar chart with formatted labels."""
        chart_title = title or f"{clean_column_name(y_col)} by {clean_column_name(x_col)}"

        # Limit color_col to low cardinality
        use_color = None
        if color_col and color_col in df.columns and 2 <= df[color_col].nunique() <= settings.MAX_CATEGORIES_FOR_COLOR:
            use_color = color_col

        fig = px.bar(
            df,
            x=x_col if orientation == "v" else y_col,
            y=y_col if orientation == "v" else x_col,
            orientation=orientation,
            color=use_color,
            color_discrete_sequence=cls.PALETTE,
            title=chart_title
        )

        fig.update_traces(marker=dict(line=dict(width=0.5, color="rgba(255,255,255,0.2)")))
        cls.apply_theme(fig, is_dark)
        fig.update_layout(height=cls.DEFAULT_HEIGHT)
        return fig

    @classmethod
    def create_line_chart(
        cls,
        df: pd.DataFrame,
        date_col: str,
        metric_col: str,
        title: Optional[str] = None,
        show_trendline: bool = True,
        is_dark: bool = True
    ) -> go.Figure:
        """Create responsive time-series line chart with optional smoothing."""
        chart_title = title or f"{clean_column_name(metric_col)} Trend Over Time"

        fig = go.Figure()

        # Primary line
        fig.add_trace(go.Scatter(
            x=df[date_col],
            y=df[metric_col],
            mode="lines+markers",
            name=clean_column_name(metric_col),
            line=dict(color=cls.PALETTE[0], width=2.5),
            marker=dict(size=5, color=cls.PALETTE[0]),
            fill="tozeroy",
            fillcolor="rgba(59, 130, 246, 0.12)" if is_dark else "rgba(59, 130, 246, 0.08)"
        ))

        # Rolling average if present
        if "rolling_avg" in df.columns:
            fig.add_trace(go.Scatter(
                x=df[date_col],
                y=df["rolling_avg"],
                mode="lines",
                name="Trend (Moving Avg)",
                line=dict(color="#10B981", width=2, dash="dash")
            ))

        fig.update_layout(title=chart_title, height=cls.DEFAULT_HEIGHT)
        cls.apply_theme(fig, is_dark)
        return fig

    @classmethod
    def create_histogram(
        cls,
        df: pd.DataFrame,
        col: str,
        title: Optional[str] = None,
        nbins: int = 30,
        is_dark: bool = True
    ) -> go.Figure:
        """Create distribution histogram."""
        chart_title = title or f"Distribution of {clean_column_name(col)}"

        # Sample if large
        sample_df = df.sample(n=min(len(df), settings.VISUALIZATION_SAMPLE_SIZE), random_state=42) if len(df) > settings.VISUALIZATION_SAMPLE_SIZE else df

        fig = px.histogram(
            sample_df,
            x=col,
            nbins=nbins,
            color_discrete_sequence=[cls.PALETTE[2]],
            title=chart_title
        )
        cls.apply_theme(fig, is_dark)
        fig.update_layout(height=cls.DEFAULT_HEIGHT)
        return fig

    @classmethod
    def create_box_plot(
        cls,
        df: pd.DataFrame,
        numeric_col: str,
        category_col: Optional[str] = None,
        title: Optional[str] = None,
        is_dark: bool = True
    ) -> go.Figure:
        """Create clean box plot for spread and outlier detection, limited to top categories."""
        chart_title = title or f"Distribution of {clean_column_name(numeric_col)}"

        # Filter to top categories to avoid unreadable box plots
        if category_col and category_col in df.columns:
            top_cats = df[category_col].value_counts().head(settings.MAX_CATEGORIES_FOR_BOX).index
            filtered = df[df[category_col].isin(top_cats)]
            sample_df = filtered.sample(n=min(len(filtered), settings.VISUALIZATION_SAMPLE_SIZE), random_state=42) if len(filtered) > settings.VISUALIZATION_SAMPLE_SIZE else filtered

            fig = px.box(
                sample_df,
                x=category_col,
                y=numeric_col,
                color_discrete_sequence=cls.PALETTE,
                points="outliers",
                title=chart_title
            )
            fig.update_layout(showlegend=False)
        else:
            sample_df = df.sample(n=min(len(df), settings.VISUALIZATION_SAMPLE_SIZE), random_state=42) if len(df) > settings.VISUALIZATION_SAMPLE_SIZE else df
            fig = px.box(
                sample_df,
                y=numeric_col,
                color_discrete_sequence=cls.PALETTE,
                points="outliers",
                title=chart_title
            )

        cls.apply_theme(fig, is_dark)
        fig.update_layout(height=cls.DEFAULT_HEIGHT)
        return fig

    @classmethod
    def create_scatter_plot(
        cls,
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        color_col: Optional[str] = None,
        title: Optional[str] = None,
        is_dark: bool = True
    ) -> go.Figure:
        """Create interactive scatter plot with fast sampling and single trendline."""
        chart_title = title or f"{clean_column_name(x_col)} vs {clean_column_name(y_col)}"

        # Sample max points for instant rendering
        sample_df = df.sample(n=min(len(df), settings.VISUALIZATION_SAMPLE_SIZE), random_state=42) if len(df) > settings.VISUALIZATION_SAMPLE_SIZE else df

        # ONLY use color_col if it exists and has <= MAX_CATEGORIES_FOR_COLOR categories
        use_color = None
        if color_col and color_col in sample_df.columns and 2 <= sample_df[color_col].nunique() <= settings.MAX_CATEGORIES_FOR_COLOR:
            use_color = color_col

        clean_pts = sample_df.dropna(subset=[x_col, y_col])
        is_x_continuous = pd.api.types.is_numeric_dtype(sample_df[x_col]) or pd.api.types.is_datetime64_any_dtype(sample_df[x_col])
        is_y_continuous = pd.api.types.is_numeric_dtype(sample_df[y_col])
        compute_trendline = "ols" if (use_color is None and is_x_continuous and is_y_continuous and len(clean_pts) > 5) else None

        fig = px.scatter(
            sample_df,
            x=x_col,
            y=y_col,
            color=use_color,
            color_discrete_sequence=cls.PALETTE,
            trendline=compute_trendline,
            title=chart_title,
            opacity=0.75
        )
        cls.apply_theme(fig, is_dark)
        fig.update_layout(height=cls.DEFAULT_HEIGHT)
        return fig

    @classmethod
    def create_donut_chart(
        cls,
        df: pd.DataFrame,
        names_col: str,
        values_col: Optional[str] = None,
        title: Optional[str] = None,
        is_dark: bool = True
    ) -> go.Figure:
        """Create modern donut chart with central cutout."""
        chart_title = title or f"Composition by {clean_column_name(names_col)}"

        fig = px.pie(
            df,
            names=names_col,
            values=values_col if values_col in df.columns else None,
            hole=0.45,
            color_discrete_sequence=cls.PALETTE,
            title=chart_title
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        cls.apply_theme(fig, is_dark)
        fig.update_layout(height=cls.DEFAULT_HEIGHT)
        return fig

    @classmethod
    def create_correlation_heatmap(
        cls,
        corr_matrix: pd.DataFrame,
        title: str = "Feature Correlation Matrix",
        is_dark: bool = True
    ) -> go.Figure:
        """Create interactive correlation heatmap with coefficient annotations."""
        if corr_matrix.empty:
            fig = go.Figure()
            fig.update_layout(title="Not enough numeric columns for correlation matrix.")
            return fig

        cols = list(corr_matrix.columns)
        clean_cols = [clean_column_name(c) for c in cols]
        colorscale = "RdBu_r" if not is_dark else "Viridis"

        fig = px.imshow(
            corr_matrix.values,
            x=clean_cols,
            y=clean_cols,
            color_continuous_scale=colorscale,
            zmin=-1.0,
            zmax=1.0,
            title=title,
            text_auto=".2f"
        )
        cls.apply_theme(fig, is_dark)
        fig.update_layout(height=max(400, min(600, len(cols) * 35)))
        return fig

    @classmethod
    def create_area_chart(
        cls,
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        title: Optional[str] = None,
        is_dark: bool = True
    ) -> go.Figure:
        """Create sleek area chart with smooth gradient opacity fill."""
        chart_title = title or f"{clean_column_name(y_col)} Area Trend"
        # Sort by x if possible
        plot_df = df[[x_col, y_col]].dropna().sort_values(by=x_col)
        if len(plot_df) > 500:
            plot_df = plot_df.groupby(x_col, observed=True)[y_col].mean().reset_index()

        fig = px.area(
            plot_df,
            x=x_col,
            y=y_col,
            title=chart_title,
            color_discrete_sequence=[cls.PALETTE[0]]
        )
        cls.apply_theme(fig, is_dark)
        fig.update_traces(line=dict(width=2), fillcolor="rgba(99, 102, 241, 0.25)" if is_dark else "rgba(99, 102, 241, 0.15)")
        fig.update_layout(height=cls.DEFAULT_HEIGHT)
        return fig

    @classmethod
    def create_pie_chart(
        cls,
        df: pd.DataFrame,
        names_col: str,
        values_col: Optional[str] = None,
        title: Optional[str] = None,
        is_dark: bool = True
    ) -> go.Figure:
        """Create sleek full pie chart."""
        chart_title = title or f"Proportions by {clean_column_name(names_col)}"
        fig = px.pie(
            df,
            names=names_col,
            values=values_col if (values_col and values_col in df.columns) else None,
            hole=0,
            color_discrete_sequence=cls.PALETTE,
            title=chart_title
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        cls.apply_theme(fig, is_dark)
        fig.update_layout(height=cls.DEFAULT_HEIGHT)
        return fig

    @classmethod
    def create_horizontal_bar_chart(
        cls,
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        title: Optional[str] = None,
        color_col: Optional[str] = None,
        is_dark: bool = True
    ) -> go.Figure:
        """Create sleek horizontal bar chart with top category ranking."""
        chart_title = title or f"{clean_column_name(y_col)} by {clean_column_name(x_col)}"
        return cls.create_bar_chart(
            df, x_col=x_col, y_col=y_col, title=chart_title, orientation="h",
            color_col=color_col, is_dark=is_dark
        )

    @classmethod
    def create_pivot_heatmap(
        cls,
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        val_col: Optional[str] = None,
        agg_func: str = "count",
        title: Optional[str] = None,
        is_dark: bool = True
    ) -> go.Figure:
        """Create 2D contingency or metric aggregation heatmap."""
        chart_title = title or f"Heatmap: {clean_column_name(y_col)} vs {clean_column_name(x_col)}"
        try:
            if val_col and val_col in df.columns:
                clean_df = df.dropna(subset=[x_col, y_col, val_col])
                # Limit categories for readability
                top_x = clean_df[x_col].value_counts().head(12).index
                top_y = clean_df[y_col].value_counts().head(12).index
                sub_df = clean_df[clean_df[x_col].isin(top_x) & clean_df[y_col].isin(top_y)]
                pivot = sub_df.pivot_table(index=y_col, columns=x_col, values=val_col, aggfunc=agg_func, fill_value=0)
            else:
                clean_df = df.dropna(subset=[x_col, y_col])
                top_x = clean_df[x_col].value_counts().head(12).index
                top_y = clean_df[y_col].value_counts().head(12).index
                sub_df = clean_df[clean_df[x_col].isin(top_x) & clean_df[y_col].isin(top_y)]
                pivot = pd.crosstab(sub_df[y_col], sub_df[x_col])

            colorscale = "Viridis" if is_dark else "Blues"
            fig = px.imshow(
                pivot.values,
                x=[str(c) for c in pivot.columns],
                y=[str(r) for r in pivot.index],
                color_continuous_scale=colorscale,
                title=chart_title,
                labels=dict(x=clean_column_name(x_col), y=clean_column_name(y_col), color="Value"),
                text_auto=True
            )
            cls.apply_theme(fig, is_dark)
            fig.update_layout(height=max(400, min(550, len(pivot) * 35)))
            return fig
        except Exception as e:
            logger.warning(f"Failed to generate pivot heatmap: {e}")
            fig = go.Figure()
            fig.update_layout(title="Heatmap requires valid category combinations.")
            cls.apply_theme(fig, is_dark)
            return fig

    @classmethod
    def build_custom_chart(
        cls,
        df: pd.DataFrame,
        chart_type: str,
        x_col: str,
        y_col: Optional[str] = None,
        agg_func: str = "sum",
        color_col: Optional[str] = None,
        sort_order: str = "desc",
        top_n: Union[int, str] = 10,
        title: Optional[str] = None,
        x_title: Optional[str] = None,
        y_title: Optional[str] = None,
        show_labels: bool = False,
        show_legend: bool = True,
        is_dark: bool = True
    ) -> go.Figure:
        """
        Universal builder supporting all 10 chart formats with dynamic aggregation,
        sorting, top-N pruning, axis customizations, and professional enterprise styling.
        """
        # Normalize chart type by stripping any emoji prefixes
        clean_type = str(chart_type).strip()
        for emoji in ["📊", "↔️", "📈", "📉", "🍩", "🥧", "✨", "📶", "📦", "🔥"]:
            clean_type = clean_type.replace(emoji, "").strip()

        actual_y = None if (y_col in (None, "None", "", "Count of Records")) else y_col
        actual_color = None if (color_col in (None, "None", "")) else color_col

        if not title or str(title).strip().lower() in ("undefined", "none", "null", "") or "undefined" in str(title).lower():
            if actual_y:
                clean_title = f"{str(agg_func).capitalize()} of {clean_column_name(actual_y)} by {clean_column_name(x_col)}"
            else:
                clean_title = f"{clean_type} by {clean_column_name(x_col)}"
        else:
            clean_title = str(title).strip()
        
        agg_map = {
            "sum": "sum",
            "average": "mean",
            "mean": "mean",
            "count": "count",
            "minimum": "min",
            "min": "min",
            "maximum": "max",
            "max": "max",
            "median": "median",
            "distinct count": "nunique",
            "distinct": "nunique",
            "nunique": "nunique",
            "unique": "nunique",
            "standard deviation": "std",
            "std": "std",
            "stdev": "std",
        }
        agg_lower = agg_map.get(str(agg_func).lower().strip(), "sum")

        if x_col not in df.columns:
            raise ValueError(f"Column '{x_col}' does not exist in dataset.")

        if actual_y and actual_y not in df.columns:
            raise ValueError(f"Column '{actual_y}' does not exist in dataset.")

        if actual_y and agg_lower in ("sum", "mean", "median", "std") and not pd.api.types.is_numeric_dtype(df[actual_y]):
            raise ValueError(f"Aggregation '{agg_func}' requires a numeric metric for Y-axis (found '{actual_y}').")

        # Helper to apply top_n and sort
        def prune_and_sort(data: pd.DataFrame, sort_by: str, asc: bool) -> pd.DataFrame:
            res = data.sort_values(by=sort_by, ascending=asc)
            if isinstance(top_n, int) and top_n > 0:
                res = res.head(top_n)
            return res

        def finalize_fig(f: go.Figure) -> go.Figure:
            if f is not None:
                if x_title:
                    f.update_xaxes(title_text=x_title)
                if y_title:
                    f.update_yaxes(title_text=y_title)
                if show_legend is not None:
                    f.update_layout(showlegend=show_legend)
                if show_labels:
                    try:
                        f.update_traces(textposition="outside")
                    except Exception:
                        pass
            return f

        asc = (sort_order == "asc")

        # 1. Bar Chart (Vertical)
        if clean_type in ("Bar Chart", "Bar"):
            if actual_y and actual_y in df.columns:
                grouped = df.groupby(x_col, observed=True)[actual_y].agg(agg_lower).reset_index()
                grouped = prune_and_sort(grouped, actual_y, asc)
                return finalize_fig(cls.create_bar_chart(grouped, x_col=x_col, y_col=actual_y, title=clean_title, orientation="v", color_col=actual_color, is_dark=is_dark))
            else:
                counts = df[x_col].value_counts().reset_index()
                counts.columns = [x_col, "count"]
                counts = prune_and_sort(counts, "count", asc)
                return finalize_fig(cls.create_bar_chart(counts, x_col=x_col, y_col="count", title=clean_title, orientation="v", color_col=actual_color, is_dark=is_dark))

        # 2. Horizontal Bar Chart
        elif clean_type in ("Horizontal Bar Chart", "Horizontal Bar"):
            if actual_y and actual_y in df.columns:
                grouped = df.groupby(x_col, observed=True)[actual_y].agg(agg_lower).reset_index()
                grouped = prune_and_sort(grouped, actual_y, not asc)  # Reverse for bottom-to-top visual
                return finalize_fig(cls.create_horizontal_bar_chart(grouped, x_col=x_col, y_col=actual_y, title=clean_title, color_col=actual_color, is_dark=is_dark))
            else:
                counts = df[x_col].value_counts().reset_index()
                counts.columns = [x_col, "count"]
                counts = prune_and_sort(counts, "count", not asc)
                return finalize_fig(cls.create_horizontal_bar_chart(counts, x_col=x_col, y_col="count", title=clean_title, color_col=actual_color, is_dark=is_dark))

        # 3. Line Chart
        elif clean_type in ("Line Chart", "Line"):
            if actual_y and actual_y in df.columns:
                plot_df = df[[x_col, actual_y]].dropna()
                plot_df = plot_df.groupby(x_col, observed=True)[actual_y].agg(agg_lower).reset_index()
                plot_df = plot_df.sort_values(by=x_col, ascending=True)
                return finalize_fig(cls.create_line_chart(plot_df, date_col=x_col, metric_col=actual_y, title=clean_title, is_dark=is_dark))
            else:
                counts = df[x_col].value_counts().reset_index()
                counts.columns = [x_col, "count"]
                counts = counts.sort_values(by=x_col, ascending=True)
                return finalize_fig(cls.create_line_chart(counts, date_col=x_col, metric_col="count", title=clean_title, is_dark=is_dark))

        # 4. Area Chart
        elif clean_type in ("Area Chart", "Area"):
            metric = actual_y if (actual_y and actual_y in df.columns) else None
            if metric:
                plot_df = df[[x_col, metric]].dropna()
                plot_df = plot_df.groupby(x_col, observed=True)[metric].agg(agg_lower).reset_index()
                plot_df = plot_df.sort_values(by=x_col, ascending=True)
                return finalize_fig(cls.create_area_chart(plot_df, x_col=x_col, y_col=metric, title=clean_title, is_dark=is_dark))
            else:
                counts = df[x_col].value_counts().reset_index()
                counts.columns = [x_col, "count"]
                counts = counts.sort_values(by=x_col, ascending=True)
                return finalize_fig(cls.create_area_chart(counts, x_col=x_col, y_col="count", title=clean_title, is_dark=is_dark))

        # 5. Donut Chart
        elif clean_type in ("Donut Chart", "Donut"):
            if actual_y and actual_y in df.columns:
                d_df = df.groupby(x_col, observed=True)[actual_y].agg(agg_lower).reset_index()
                d_df = prune_and_sort(d_df, actual_y, False)
                return finalize_fig(cls.create_donut_chart(d_df, names_col=x_col, values_col=actual_y, title=clean_title, is_dark=is_dark))
            else:
                counts = df[x_col].value_counts().reset_index()
                counts.columns = [x_col, "count"]
                counts = prune_and_sort(counts, "count", False)
                return finalize_fig(cls.create_donut_chart(counts, names_col=x_col, values_col="count", title=clean_title, is_dark=is_dark))

        # 6. Pie Chart
        elif clean_type in ("Pie Chart", "Pie"):
            if actual_y and actual_y in df.columns:
                p_df = df.groupby(x_col, observed=True)[actual_y].agg(agg_lower).reset_index()
                p_df = prune_and_sort(p_df, actual_y, False)
                return finalize_fig(cls.create_pie_chart(p_df, names_col=x_col, values_col=actual_y, title=clean_title, is_dark=is_dark))
            else:
                counts = df[x_col].value_counts().reset_index()
                counts.columns = [x_col, "count"]
                counts = prune_and_sort(counts, "count", False)
                return finalize_fig(cls.create_pie_chart(counts, names_col=x_col, values_col="count", title=clean_title, is_dark=is_dark))

        # 7. Scatter Plot
        elif clean_type in ("Scatter Plot", "Scatter"):
            y_coord = actual_y if (actual_y and actual_y in df.columns) else x_col
            return finalize_fig(cls.create_scatter_plot(df, x_col=x_col, y_col=y_coord, color_col=actual_color, title=clean_title, is_dark=is_dark))

        # 8. Histogram
        elif clean_type in ("Histogram", "Dist"):
            return finalize_fig(cls.create_histogram(df, col=x_col, title=clean_title, is_dark=is_dark))

        # 9. Box Plot
        elif clean_type in ("Box Plot", "Box"):
            if actual_y and actual_y in df.columns:
                return finalize_fig(cls.create_box_plot(df, numeric_col=actual_y, category_col=x_col, title=clean_title, is_dark=is_dark))
            else:
                return finalize_fig(cls.create_box_plot(df, numeric_col=x_col, title=clean_title, is_dark=is_dark))

        # 10. Heatmap
        elif clean_type in ("Heatmap", "2D Heatmap"):
            if actual_y and actual_y in df.columns and actual_y != x_col:
                if pd.api.types.is_numeric_dtype(df[actual_y]) and actual_color and actual_color in df.columns:
                    return finalize_fig(cls.create_pivot_heatmap(df, x_col=x_col, y_col=actual_color, val_col=actual_y, agg_func=agg_lower, title=clean_title, is_dark=is_dark))
                else:
                    return finalize_fig(cls.create_pivot_heatmap(df, x_col=x_col, y_col=actual_y, val_col=None, agg_func="count", title=clean_title, is_dark=is_dark))
            else:
                other_cats = [c for c in df.select_dtypes(include=["object", "string", "category"]).columns if c != x_col]
                y_dim = other_cats[0] if other_cats else x_col
                return finalize_fig(cls.create_pivot_heatmap(df, x_col=x_col, y_col=y_dim, val_col=None, agg_func="count", title=clean_title, is_dark=is_dark))

        # Fallback default
        counts = df[x_col].value_counts().head(10).reset_index()
        counts.columns = [x_col, "count"]
        return finalize_fig(cls.create_bar_chart(counts, x_col=x_col, y_col="count", title=clean_title, is_dark=is_dark))
