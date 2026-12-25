import json

import pytest
import yaml

from kaname.images import article_images, image_url
from kaname.composer import image_block
from kaname.publication import export_notes, ExportError
from kaname.state import State
from kaname.publication.snapshot import load_snapshot
from kaname_web.artifact import finish_html
from bs4 import BeautifulSoup
from test_batch import setup


ARTICLE = b'''<article><p>Architecture and evaluation</p>
<figure><img src="/architecture.png" alt="Architecture diagram">
<figcaption>Evaluation architecture</figcaption></figure>
<p>More details</p></article>'''


def select(h, after='key_point_1', image_id='img-1'):
    h.fetcher.pages['https://example.com/a'] = ARTICLE
    response = json.loads(h.sdk.text)
    response['images'] = [dict(image_id=image_id, after=after)]
    h.sdk.text = json.dumps(response)


@pytest.mark.parametrize('after', ['summary', 'key_point_1', 'key_point_2', 'positioning'])
def test_standard_places_images_and_exports_same_bytes_without_extra_calls(harness, tmp_path, after):
    h = harness
    select(h, after)
    result = h.pipeline.run()
    assert result.saved == 1 and len(h.sdk.calls) == 1
    assert result.image_observations == dict(articles=1, with_candidates=1, candidates=1,
        selected=1, zero_selected_with_candidates=0, input_truncated=0)
    assert 'architecture.png' not in result.to_bytes().decode()
    row = State(h.store).rows[0]
    data = h.store.read(row['note_object'])
    text = data.decode()
    meta = yaml.safe_load(text.split('---', 2)[1])
    image = meta['article_images'][0]
    assert image == dict(image_id='img-1', url='https://example.com/architecture.png',
                         alt='Architecture diagram', after=after)
    assert image_block(image) in text
    anchor = {'summary': '> 本文に基づく要約です。', 'key_point_1': '- 要点',
              'key_point_2': '- 追加要点', 'positioning': '技術記事の内容を整理した資料です。後から技術判断を確認する際に参照できます。'}[after]
    assert anchor + image_block(image) in text
    content = json.loads(h.sdk.calls[0]['contents'])
    assert content['metadata']['image_candidates'][0]['image_id'] == 'img-1'
    assert 'architecture.png' not in h.sdk.calls[0]['contents']
    assert '![' not in content['article_markdown']
    assert '- Word count: 9\n' in text
    output = tmp_path / 'export'
    assert export_notes(h.store, output)['notes'] == 1
    entry = json.loads((output / 'manifest.json').read_bytes())['notes'][0]
    assert (output / entry['path']).read_bytes() == data
    assert h.pipeline.run().saved == 0 and len(h.sdk.calls) == 1


@pytest.mark.parametrize('batch', [False, True])
def test_zero_image_selection_is_observed_without_failure_or_retry(harness, batch):
    h = harness
    h.fetcher.pages['https://example.com/a'] = ARTICLE
    sdk = setup(h) if batch else None
    result = h.pipeline.run()
    if batch:
        sdk.finish()
        h.app.llm.max_calls_per_run = 0
        result = h.pipeline.run()
        usage = [json.loads(h.store.read(name)) for name in h.store.list('runs/')
                 if json.loads(h.store.read(name))['record_kind'] == 'batch_usage']
        observed = usage[0]['image_observations']
        assert result.image_observations['articles'] == 0  # Not counted twice on collection.
    else:
        observed = result.image_observations
    assert result.status == 'success'
    assert observed == dict(articles=1, with_candidates=1, candidates=1,
        selected=0, zero_selected_with_candidates=1, input_truncated=0)
    assert h.pipeline.run().saved == 0
    assert len(sdk.created if batch else h.sdk.calls) == 1


def test_batch_retains_candidates_through_recovery_and_no_double_charge(harness, tmp_path):
    h = harness
    select(h, 'summary')
    sdk = setup(h)
    assert h.pipeline.run().batch_submitted == 1
    ledger = json.loads(h.store.read(h.store.list('state/batches/')[0]))
    assert ledger['items'][0]['image_candidates'][0]['url'] == 'https://example.com/architecture.png'
    sdk.finish()
    h.app.llm.max_calls_per_run = 0
    assert h.pipeline.run().batch_saved == 1
    assert export_notes(h.store, tmp_path / 'export')['notes'] == 1
    assert h.pipeline.run().batch_saved == 0
    assert len(sdk.created) == 1 and not h.sdk.calls
    assert len(h.store.list('state/receipts/')) == 1
    assert len([name for name in h.store.list('runs/')
                if json.loads(h.store.read(name))['record_kind'] == 'batch_usage']) == 1


def test_extracts_body_images_resolves_lazy_url_and_respects_input_cut():
    raw = b'''<nav><img src="/logo.png" alt="logo"></nav><article>
        <figure><img src="data:image/png;base64,abc" data-src="//cdn.example.com/plot.png" alt="Plot">
        <figcaption>Measured result</figcaption></figure>
        <img src="/pixel.png" width="1" alt="Pixel">
        <figure><img src="/later.png" alt="Later"><figcaption>Beyond the cut</figcaption></figure>
        </article>'''
    images = article_images(raw, 'https://example.com/a', 'Plot Measured result Pixel')
    assert len(images) == 1 and images[0]['url'] == 'https://cdn.example.com/plot.png'
    assert images[0]['caption'] == 'Measured result'


@pytest.mark.parametrize('alt', ['ConvApparel1_Counterfactual', 'metric*score',
                                  r'array\_value', 'Array[0]', 'cost_$5'])
def test_candidate_matches_converted_escaped_alt_without_changing_it(alt):
    from kaname.converter import Converter
    from kaname.html_cleaner import clean_html
    from kaname.normalize import normalize_markdown

    raw = f'<article><p>Measured results</p><img src="/plot.png" alt="{alt}"></article>'.encode()
    markdown = normalize_markdown(Converter().convert(clean_html(raw)))
    images = article_images(raw, 'https://example.com/a', markdown)
    assert len(images) == 1 and images[0]['alt'] == alt
    assert images[0]['url'] == 'https://example.com/plot.png'


def test_google_media_captions_match_inline_emphasis_and_stay_with_their_image():
    from kaname.converter import Converter
    from kaname.html_cleaner import clean_html
    from kaname.normalize import normalize_markdown

    raw = b'''<main><div class="blog-detail-wrapper">
        <div class="dynamic_media"><picture><img src="/plot-1.png" alt="First_plot"></picture>
        <div class="caption"><p>Measured impact (<b><i>black squares</i></b>).</p></div></div>
        <div class="dynamic_media"><picture><img src="/plot-2.png" alt="Second_plot"></picture>
        <div class="caption"><p><i>Different result.</i></p></div></div>
        <img src="/plot-3.png" alt="Third_plot"><div class="caption"><p>Unrelated caption.</p></div>
        </div></main>'''
    markdown = normalize_markdown(Converter().convert(clean_html(raw)))
    images = article_images(raw, 'https://example.com/a', markdown)
    assert [image['caption'] for image in images] == [
        'Measured impact (black squares).', 'Different result.', '']


def test_escaped_alt_and_media_caption_still_respect_input_cut():
    from kaname.converter import Converter
    from kaname.html_cleaner import clean_html
    from kaname.normalize import normalize_markdown

    raw = b'''<main>
        <div class="dynamic_media"><img src="/first.png" alt="First_plot">
        <div class="caption"><p><b>Visible result.</b></p></div></div>
        <h2>Input cutoff</h2>
        <div class="dynamic_media"><img src="/later.png" alt="Later_plot">
        <div class="caption"><p><b>Beyond the cutoff.</b></p></div></div>
        </main>'''
    markdown = normalize_markdown(Converter().convert(clean_html(raw)))
    cut = markdown.index('## Input cutoff')
    images = article_images(raw, 'https://example.com/a', markdown[:cut])
    assert len(images) == 1 and images[0]['url'] == 'https://example.com/first.png'
    assert images[0]['caption'] == 'Visible result.'


def test_image_url_has_browser_compatible_canonical_bytes():
    assert image_url('https://EXAMPLE.com:443/図.png?x=日本語') == 'https://example.com/%E5%9B%B3.png?x=%E6%97%A5%E6%9C%AC%E8%AA%9E'
    assert article_images(b'<img alt="Plot">', 'https://example.com/article', 'Plot') == []


@pytest.mark.parametrize('url', ['http://example.com/a.png', 'javascript:alert(1)',
    'data:image/png;base64,a', 'https://user:password@example.com/a.png',
    'https://127.0.0.1/a.png', 'https://private.local/a.png', 'https://localhost/a.png',
    'https://127.1/a.png', 'https://0x7f.0x0.0x0.0x1/a.png',
    'https://example.com/a.png?token=secret', 'https://example.com/a.png?X-Amz-Signature=secret',
    'https://example.com/a.png\n', 'https://evil\'host.example/a.png'])
def test_rejects_unsafe_image_urls(url):
    with pytest.raises(ValueError):
        image_url(url)


@pytest.mark.parametrize('image_id,after', [('img-99', 'summary'), ('img-1', 'key_point_5')])
def test_invalid_llm_image_selection_keeps_usage_without_publishing(harness, image_id, after):
    h = harness
    select(h, after, image_id)
    result = h.pipeline.run()
    assert result.saved == 0 and len(h.sdk.calls) == 1
    assert result.total_input_tokens == 100
    assert not h.store.list('notes/')


@pytest.mark.parametrize('recover', [False, True])
def test_standard_keeps_first_placement_for_repeated_image(harness, recover):
    h = harness
    select(h, 'summary')
    payload = json.loads(h.sdk.text)
    payload['images'].append(dict(image_id='img-1', after='positioning'))
    h.sdk.text = json.dumps(payload)
    if recover:
        h.store.fail_prefix = 'state/receipts/'
        first = h.pipeline.run()
        assert first.status == 'failed' and first.saved == 0 and first.llm_calls == 1
        h.store.fail_prefix = None
        h.app.llm.max_calls_per_run = 0
        result = h.pipeline.run()
        assert result.recovered == 1 and result.llm_calls == 0
    else:
        result = h.pipeline.run()
        assert result.saved == result.llm_calls == 1
        assert result.image_observations['selected'] == 1
    assert result.status == 'success' and len(h.sdk.calls) == 1
    row = State(h.store).rows[0]
    note = h.store.read(row['note_object']).decode()
    images = yaml.safe_load(note.split('---', 2)[1])['article_images']
    assert [(image['image_id'], image['after']) for image in images] == [('img-1', 'summary')]
    assert note.count(image_block(images[0])) == 1
    assert h.pipeline.run().llm_calls == 0


def test_export_rejects_moved_or_unregistered_image(harness, tmp_path):
    h = harness
    select(h)
    assert h.pipeline.run().saved == 1
    row = State(h.store).rows[0]
    receipt_path = h.store.list('state/receipts/')[0]
    receipt = json.loads(h.store.read(receipt_path))
    meta = yaml.safe_load(receipt['note'].split('---', 2)[1])
    block = image_block(meta['article_images'][0])
    modified = receipt['note'].replace(block, '').replace('## 検索キーワード', '## 検索キーワード' + block)
    receipt['note'] = modified
    h.store.data[row['note_object']] = modified.encode()
    h.store.data[receipt_path] = json.dumps(receipt).encode()
    with pytest.raises(ExportError, match='invalid_article_images'):
        export_notes(h.store, tmp_path / 'export')


def test_rendered_images_limit_csp_to_the_note_and_do_not_send_referrer(harness, tmp_path):
    h = harness
    select(h)
    h.pipeline.run()
    root = tmp_path / 'snapshot'
    export_notes(h.store, root)
    manifest, files, _ = load_snapshot(root)
    compiled = tmp_path / 'compiled'
    (compiled / 'notes').mkdir(parents=True)
    home = compiled / 'index.html'
    home.write_text('<html><head></head><body><article>Library</article></body></html>')
    note = compiled / 'notes' / (manifest['notes'][0]['id'] + '.html')
    note.write_text('<html><head></head><body><article><img src="https://example.com/architecture.png"></article></body></html>')
    finish_html(compiled, manifest, files=files)
    soup = BeautifulSoup(note.read_text(), 'html.parser')
    image = soup.find('img')
    assert image['referrerpolicy'] == 'no-referrer' and image['loading'] == 'lazy'
    policy = soup.find('meta', attrs={'http-equiv': 'Content-Security-Policy'})['content']
    assert "img-src 'self' data: https://example.com;" in policy
    assert "connect-src 'self';" in policy
    assert 'https://example.com' not in home.read_text()


@pytest.mark.parametrize('markup,code', [
    ('<img src="https://unregistered.example.com/image.png">', 'unexpected_article_image'),
    ('<img src="https://example.com/architecture.png" srcset="https://other.example.com/a.png 2x">', 'unexpected_article_image'),
    ('', 'missing_article_image')])
def test_rendered_image_mismatch_never_becomes_an_artifact(harness, tmp_path, markup, code):
    h = harness
    select(h)
    h.pipeline.run()
    root = tmp_path / 'snapshot'
    export_notes(h.store, root)
    manifest, files, _ = load_snapshot(root)
    compiled = tmp_path / 'compiled'
    (compiled / 'notes').mkdir(parents=True)
    (compiled / 'notes' / (manifest['notes'][0]['id'] + '.html')).write_text(
        '<html><head></head><body><article>' + markup + '</article></body></html>')
    with pytest.raises(ExportError, match=code):
        finish_html(compiled, manifest, files=files)
