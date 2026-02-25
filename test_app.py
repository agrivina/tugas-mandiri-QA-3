import pytest
from app import app, validate_nama, validate_nominal, validate_tanggal, hitung_total, targets
from datetime import datetime, timedelta, date

# Fixture untuk client Flask
@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

# ========== Pengujian Fungsi Validasi ==========

def test_validate_nama_valid():
    assert validate_nama("Target 123") == (True, "")

def test_validate_nama_kosong():
    assert validate_nama("") == (False, "Nama target wajib diisi.")

def test_validate_nama_terlalu_panjang():
    assert validate_nama("a" * 51) == (False, "Nama target maksimal 50 karakter.")

def test_validate_nama_karakter_terlarang():
    assert validate_nama("Target@!") == (False, "Nama target hanya boleh huruf, angka, dan spasi.")

def test_validate_nominal_valid():
    assert validate_nominal("500000") == (True, 500000)

def test_validate_nominal_bukan_angka():
    assert validate_nominal("abc") == (False, "Target nominal harus berupa angka.")

def test_validate_nominal_kurang_dari_min():
    assert validate_nominal("50000") == (False, "Target nominal minimal Rp 100.000.")

def test_validate_nominal_lebih_dari_max():
    assert validate_nominal("200000000") == (False, "Target nominal maksimal Rp 100.000.000.")

def test_validate_tanggal_valid():
    tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    valid, result = validate_tanggal(tomorrow)
    assert valid is True
    assert isinstance(result, date)

def test_validate_tanggal_format_salah():
    assert validate_tanggal("01-01-2025") == (False, "Format tanggal tidak valid.")

def test_validate_tanggal_kurang_dari_hari_ini():
    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
    assert validate_tanggal(yesterday) == (False, "Tanggal mulai tidak boleh kurang dari hari ini.")

def test_validate_tanggal_lebih_dari_setahun():
    too_far = (datetime.now() + timedelta(days=366)).strftime('%Y-%m-%d')
    assert validate_tanggal(too_far) == (False, "Tanggal mulai tidak boleh lebih dari 1 tahun ke depan.")

# ========== Pengujian Fungsi hitung_total ==========

def test_hitung_total_error_asuransi():
    hasil = hitung_total(1000000, 12, "Reguler", True, "Dana Darurat")
    assert hasil['error_asuransi'] is True
    assert hasil['diskon'] == 0
    assert hasil['biaya_asuransi'] == 0
    assert hasil['total'] == 1000000

def test_hitung_total_tanpa_asuransi_tanpa_diskon():
    hasil = hitung_total(1000000, 6, "Reguler", False, "Liburan")
    assert hasil['error_asuransi'] is False
    assert hasil['diskon'] == 0
    assert hasil['biaya_asuransi'] == 0
    assert hasil['total'] == 1000000
    assert hasil['setoran_bulanan_int'] == 166666  # 1_000_000 // 6

def test_hitung_total_tanpa_asuransi_dengan_diskon():
    hasil = hitung_total(1000000, 12, "Premium", False, "Liburan")
    assert hasil['diskon'] == 10000
    assert hasil['biaya_asuransi'] == 0
    assert hasil['total'] == 990000

def test_hitung_total_dengan_asuransi_tanpa_diskon():
    hasil = hitung_total(1000000, 6, "Reguler", True, "Liburan")
    assert hasil['biaya_asuransi'] == 50000  # 5%
    assert hasil['diskon'] == 0
    assert hasil['total'] == 1050000

def test_hitung_total_dengan_asuransi_dan_diskon():
    hasil = hitung_total(1000000, 12, "Premium", True, "Liburan")
    assert hasil['diskon'] == 10000
    assert hasil['biaya_asuransi'] == 50000
    assert hasil['total'] == 1040000

# ========== Pengujian Endpoint Flask ==========

def test_index_get(client):
    rv = client.get('/')
    assert rv.status_code == 200
    assert b'form' in rv.data or b'Target' in rv.data  # Cek ada konten form

def test_create_success(client):
    # Bersihkan daftar targets sebelumnya
    targets.clear()
    tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    data = {
        'nama': 'Liburan Bali',
        'kategori': 'Liburan',
        'nominal': '5000000',
        'jangka_waktu': '12',
        'tanggal_mulai': tomorrow,
        'status': 'Premium',
        'asuransi': 'on'
    }
    rv = client.post('/create', data=data, follow_redirects=False)
    assert rv.status_code == 200
    assert b'Liburan Bali' in rv.data
    assert len(targets) == 1
    assert targets[0]['nama'] == 'Liburan Bali'

def test_create_validation_error_nama(client):
    data = {'nama': '', 'nominal': '500000', 'jangka_waktu': '12', 'tanggal_mulai': '2025-01-01'}
    rv = client.post('/create', data=data, follow_redirects=True)
    assert b'Nama target wajib diisi' in rv.data

def test_create_validation_error_nominal(client):
    data = {'nama': 'Test', 'nominal': 'abc', 'jangka_waktu': '12', 'tanggal_mulai': '2025-01-01'}
    rv = client.post('/create', data=data, follow_redirects=True)
    assert b'Target nominal harus berupa angka' in rv.data

def test_create_validation_error_jangka(client):
    data = {'nama': 'Test', 'nominal': '500000', 'jangka_waktu': '5', 'tanggal_mulai': '2025-01-01'}
    rv = client.post('/create', data=data, follow_redirects=True)
    assert b'Jangka waktu tidak valid' in rv.data

def test_create_validation_error_tanggal(client):
    data = {'nama': 'Test', 'nominal': '500000', 'jangka_waktu': '12', 'tanggal_mulai': '01-01-2025'}
    rv = client.post('/create', data=data, follow_redirects=True)
    assert b'Format tanggal tidak valid' in rv.data

def test_create_error_asuransi_dana_darurat(client):
    tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    data = {
        'nama': 'Dana Darurat',
        'kategori': 'Dana Darurat',
        'nominal': '500000',
        'jangka_waktu': '12',
        'tanggal_mulai': tomorrow,
        'asuransi': 'on'
    }
    rv = client.post('/create', data=data, follow_redirects=True)
    assert b'Asuransi tidak tersedia untuk kategori Dana Darurat' in rv.data

def test_list_targets(client):
    rv = client.get('/list')
    assert rv.status_code == 200
    assert b'Daftar Target' in rv.data or b'targets' in rv.data

def test_list_targets_with_data(client):
    # Pastikan ada data
    targets.clear()
    targets.append({'nama': 'Test', 'kategori': 'Test', 'nominal': 100000, 'jangka_waktu': 12,
                    'tanggal_mulai': '01/01/2025', 'status': 'Reguler', 'asuransi': False,
                    'setoran': 8333, 'total': 100000, 'diskon': 0, 'biaya_asuransi': 0})
    rv = client.get('/list')
    assert b'Test' in rv.data