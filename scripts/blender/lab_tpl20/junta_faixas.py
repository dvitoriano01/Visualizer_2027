# Junta as partes renderizadas por faixa (rodar_job.py com ZENTRAW_FAIXA), codifica o mp4 com o MESMO encode do motor e grava o result.json do job.
#   blender -b --factory-startup --python junta_faixas.py -- pasta=<saida.pasta> [partes=<pasta_1>,<pasta_2>,...] [saida=<video.mp4>]
# Sem partes=, usa <pasta>/partes/*. stdout: ZPROGRESS / ZLOG / JUNTA_OK|JUNTA_ERRO e, por ultimo, ZRESULT ou ZERROR. Saida: 0 ok, 4 partes/encode, 2 uso, 1 inesperado.
# ZENTRAW_KEEP_FRAMES=1 guarda os quadros em <pasta>/frames; sem ele, os quadros das partes sao apagados DEPOIS do video pronto (como no render inteiro).
import sys, os, json, shutil, tempfile, time, importlib.util
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import mp4_util
import faixas_lib as FX
sp_ = importlib.util.spec_from_file_location('rodar_job', os.path.join(AQUI, 'rodar_job.py'))
RJ = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(RJ)
J = RJ.J


def falha(codigo, msg, saida, pasta, ref=None):
    """result.json de erro na pasta do job (mesmo formato do motor). As partes e os quadros ficam como estao."""
    m = (ref or {}).get('meta') or {}
    if pasta and os.path.isdir(pasta):
        RJ.escreve_resultado(pasta, dict(
            schema=m.get('schema', J.SCHEMA_RESULT), job_id=(ref or {}).get('job_id', 'unknown'), status='error', error=dict(code=codigo, message=msg),
            outputs=dict(video=None, frames_dir=None, sheet=None, thumbs=[], analysis=m.get('analise')),
            timings_s=dict(analysis=0.0, build=0.0, render=0.0, encode=0.0, per_frame_avg=0.0),
            frames=dict(count=0, width=0, height=0, fps=(ref or {}).get('fps', 0)),
            engine=dict(blender=m.get('blender'), template=m.get('template'), motor=m.get('motor'), git=RJ.git_sha())))
    print('JUNTA_ERRO ' + msg, flush=True)
    RJ._emit('ZERROR', dict(code=codigo, msg=msg))
    sys.stdout.flush(); os._exit(saida)


def confere_mp4(mp4, com_audio):
    if not os.path.isfile(mp4) or os.path.getsize(mp4) < 1000:
        raise RuntimeError('video nao gerado')
    try:
        mp4_util.faststart(mp4)
    except Exception as e:
        RJ.zlog('faststart falhou (video mantido): %s' % str(e)[:80], 'warn')
    info = mp4_util.inspeciona(mp4)
    vf = next((f for f in info.get('faixas', []) if f.get('tipo') == 'vide'), {})
    af = next((f for f in info.get('faixas', []) if f.get('tipo') == 'soun'), None)
    if vf.get('codec') != 'avc1' or vf.get('pix_fmt') != 'yuv420p' or (com_audio and not (af and af.get('codec') == 'mp4a')):
        raise RuntimeError('video fora do padrao web (H.264/yuv420p/AAC): %s' % json.dumps(info.get('faixas')))
    return info


def juntar(pasta, pastas_partes=None, saida=None):
    """-> caminho do result.json. Encerra o processo com ZERROR se as partes nao fecham."""
    pasta = os.path.abspath(pasta).replace('\\', '/')
    pastas_partes = pastas_partes or FX.achar_partes(pasta)
    if not pastas_partes:
        falha('E_RENDER', 'nenhuma parte em %s/partes' % pasta, J.SAIDA['render'], pasta)
    partes, problemas = FX.confere_partes(pastas_partes)
    ref = partes[0][0] if partes else next((e for e in map(FX.le_estado, pastas_partes) if e), None)
    if problemas:
        falha('E_RENDER', '; '.join(problemas)[:600], J.SAIDA['render'], pasta, ref)
    os.makedirs(pasta, exist_ok=True)
    nf, fps, w, h = ref['nf'], ref['fps'], ref['w'], ref['h']
    mp4 = os.path.abspath(saida or os.path.join(pasta, ref['job_id'] + '.mp4')).replace('\\', '/')
    t = time.perf_counter()
    RJ.zprogress('encoding', 0, 1)
    tmp = tempfile.mkdtemp(prefix='junta_', dir=pasta).replace('\\', '/')
    try:
        for e, p in partes:
            for q in range(e['ini'], e['fim'] + 1):
                n = FX.nome_quadro(q)
                try:
                    os.link(os.path.join(p, n), os.path.join(tmp, n))      # hardlink: nao duplica os quadros no disco
                except OSError:
                    shutil.copyfile(os.path.join(p, n), os.path.join(tmp, n))   # parte em outro disco
        try:
            RJ.encode(tmp, nf, fps, w, h, ref['audio'], ref['t0'], mp4, ref['mux_audio'], ref['marca'])
            info = confere_mp4(mp4, ref['mux_audio'])
        except Exception as ex:
            shutil.rmtree(tmp, ignore_errors=True)
            falha('E_ENCODE', 'falha ao codificar o video: %s' % str(ex)[:200], J.SAIDA['render'], pasta, ref)
        idx = sorted(set(max(1, min(nf, int(round(nf * u)))) for u in (0.05, 0.25, 0.45, 0.6, 0.75, 0.95)))
        pngs = [tmp + '/' + FX.nome_quadro(i) for i in idx]
        folha = pasta + '/folha_quadros.png'
        RJ.folha(pngs, folha)
        thumbs = RJ.miniaturas(pngs[:3], pasta, 'thumb')
        fdir = None
        if os.environ.get('ZENTRAW_KEEP_FRAMES', '0') == '1':
            fdir = pasta + '/frames'
            shutil.rmtree(fdir, ignore_errors=True)
            os.rename(tmp, fdir)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    encode_s = time.perf_counter() - t
    RJ.zprogress('encoding', 1, 1)
    analise = ref['meta'].get('analise')
    res = FX.resultado_junto(partes, dict(video=mp4, frames_dir=fdir, sheet=folha, thumbs=thumbs, analysis=analise), encode_s, RJ.git_sha())
    p_res = RJ.escreve_resultado(pasta, res)
    with open(os.path.join(pasta, 'timings.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(timings_s=res['timings_s'], detalhe=dict(mp4=info, partes=[
            dict(ini=e['ini'], fim=e['fim'], tentativas=e.get('tentativas'), reaproveitados=e.get('reaproveitados'), render_s=round(e['meta']['timings']['render'], 2),
                 quadro_mediana_s=e['meta'].get('quadro_mediana_s'), total_s=e['meta'].get('total_s')) for e, _ in partes])), f, indent=2)
    if os.environ.get('ZENTRAW_KEEP_FRAMES', '0') != '1':           # so os quadros; faixa.json fica (historico)
        for _e, p in partes:
            FX.apaga_quadros(p)
    print('JUNTA_OK ' + json.dumps(dict(video=mp4, quadros=nf, partes=len(partes), bytes=os.path.getsize(mp4))), flush=True)
    return p_res


def main():
    kv = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) if '=' in a)
    if 'pasta' not in kv:
        falha('E_SPEC', 'uso: -- pasta=<saida.pasta> [partes=a,b] [saida=video.mp4]', J.SAIDA['validacao'], None)
    try:
        p = juntar(kv['pasta'], [x for x in kv.get('partes', '').split(',') if x] or None, kv.get('saida'))
    except Exception as e:
        import traceback
        sys.stderr.write(traceback.format_exc())
        falha('E_UNEXPECTED', str(e)[:200], J.SAIDA['inesperado'], kv['pasta'])
    RJ._emit('ZRESULT', dict(status='ok', result=p))
    sys.stdout.flush(); os._exit(0)


if __name__ == '__main__':
    main()
