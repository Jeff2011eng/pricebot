import typer

from pricebot.core.pipeline import PipelineConfig, run_pipeline

app = typer.Typer(add_completion=False)


@app.command()
def health() -> None:
    typer.echo("ok")


@app.command()
def run(
    keyword: str = typer.Option(..., "--keyword"),
    platform: str = typer.Option(..., "--platform"),
    limit: int = typer.Option(200, "--limit"),
    out: str = typer.Option(..., "--out"),
    db: str = typer.Option("pricebot.db", "--db"),
) -> None:
    platforms = [p.strip() for p in platform.split(",") if p.strip()]
    if not platforms:
        raise typer.BadParameter("platform is required")
    products = run_pipeline(
        keyword,
        PipelineConfig(
            platforms=platforms,
            limit=limit,
            out_dir=out,
            db_path=db,
        ),
    )
    typer.echo(f"products={len(products)}")


def main() -> None:
    app()
