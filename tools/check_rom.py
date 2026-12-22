from hashlib import sha1
import objects
SHA1 = 'f5e6e770a681bb6eba255e2584f9ed343e5d9f98'
def check():
    h = sha1(objects.ROM).hexdigest()
    if h != SHA1: raise SystemExit(f'rom/animalbreeder3.gbc has SHA-1 {h}, expected {SHA1}')
if __name__ == '__main__':
    check(); print('ok')
