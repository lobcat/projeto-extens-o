from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# ── Rota principal ──────────────────────────────────────────────────────────
@app.route('/')
def home():
    return render_template('index.html')


# ── Rota legada (mantida para compatibilidade) ──────────────────────────────
@app.route('/processar_nota', methods=['POST'])
def processar_nota():
    dados = request.get_json()
    nota  = dados.get('nota', '')
    if len(nota) < 2:
        return jsonify({"erro": "Nota inválida"}), 400

    nota_formatada = f"{nota[0].lower()}/{nota[1]}"
    return jsonify({
        "nota_vexflow": nota_formatada,
        "mensagem": f"Nota {nota} processada com sucesso!"
    })


# ── Rota de análise com music21 ─────────────────────────────────────────────
@app.route('/analisar_notas', methods=['POST'])
def analisar_notas():
    """
    Recebe lista de notas e retorna análise musical via music21.
    Corpo esperado: { "notas": [{"nota": "C4", "duracao": "q"}, ...] }
    """
    try:
        from music21 import stream, note, pitch, analysis, interval
        from collections import Counter

        dados      = request.get_json()
        lista_notas = dados.get('notas', [])

        if not lista_notas:
            return jsonify({"erro": "Nenhuma nota recebida"}), 400

        # Mapa de duração (VexFlow → music21)
        dur_map = {'w': 1.0, 'h': 0.5, 'q': 0.25, '8': 0.125}

        # Monta o stream music21
        s = stream.Stream()
        for item in lista_notas:
            nome_nota = item.get('nota', '')
            dur_vex   = item.get('duracao', 'q')

            try:
                # music21 aceita: "C4", "D#5", "Bb3"
                p = pitch.Pitch(nome_nota)
                n = note.Note(p)
                n.quarterLength = dur_map.get(dur_vex, 0.25) * 4  # converte para quarter notes
                s.append(n)
            except Exception:
                pass  # ignora nota inválida

        if not s.notes:
            return jsonify({"erro": "Nenhuma nota válida para análise"}), 400

        # ── Tonalidade ──
        tonalidade = None
        try:
            key = s.analyze('key')
            tonalidade = f"{key.tonic.name} {key.mode}"
        except Exception:
            pass

        # ── Intervalo mais comum ──
        intervalo_comum = None
        try:
            intervalos = []
            notas_lista = list(s.notes)
            for i in range(len(notas_lista) - 1):
                iv = interval.Interval(notas_lista[i], notas_lista[i + 1])
                intervalos.append(iv.niceName)
            if intervalos:
                intervalo_comum = Counter(intervalos).most_common(1)[0][0]
        except Exception:
            pass

        # ── Classes de notas únicas ──
        notas_unicas = sorted(set(n.pitch.name for n in s.notes))

        return jsonify({
            "total_notas":     len(s.notes),
            "tonalidade":      tonalidade,
            "intervalo_comum": intervalo_comum,
            "notas_unicas":    notas_unicas
        })

    except ImportError:
        return jsonify({
            "erro": "music21 não instalado. Execute: pip install music21"
        }), 500
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


# ── Inicialização ───────────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run(debug=True)
